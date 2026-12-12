"""Configuracao da Caixinha: o HA acha a caixinha na rede, ela mostra um codigo na tela, voce digita aqui e
a integracao manda para ela o MQTT e o acesso ao HA (painel Casa) e cria o MPD - tudo sozinho."""
from __future__ import annotations

import inspect
import logging
import secrets
from datetime import timedelta
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN
from homeassistant.auth.providers import homeassistant as auth_ha
from homeassistant.config_entries import SOURCE_USER, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry, entity_registry
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import slugify

try:
    from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
except ImportError:  # HA antigo
    from homeassistant.components.zeroconf import ZeroconfServiceInfo

from . import api
from .const import CONF_ID, CONF_NODE, CONF_USUARIO, DOMAIN, MPD_PORTA

_LOGGER = logging.getLogger(__name__)
SEM_ROTA = ("localhost", "127.0.0.1", "core-mosquitto", "")


async def _ip_do_ha(hass: HomeAssistant) -> str:
    from homeassistant.components import network
    return await network.async_get_source_ip(hass)


async def _broker(hass: HomeAssistant) -> tuple[str, int]:
    """Onde a caixinha acha o broker: o mesmo do HA; se for o app Mosquitto (nome interno), o IP do HA."""
    ent = hass.config_entries.async_entries("mqtt")
    dados = {**ent[0].data, **getattr(ent[0], "options", {})} if ent else {}
    host = str(dados.get("broker") or "")
    if host in SEM_ROTA or "mosquitto" in host or ("." not in host and ":" not in host):
        host = await _ip_do_ha(hass)
    return host, int(dados.get("port") or 1883)


async def _url_do_ha(hass: HomeAssistant) -> str:
    try:
        url = get_url(hass, allow_external=False, prefer_external=False)
    except NoURLAvailableError:
        url = ""
    if not url or "homeassistant.local" in url or "localhost" in url:
        url = f"http://{await _ip_do_ha(hass)}:{hass.http.server_port or 8123}"
    return url.rstrip("/")


async def cria_usuario(hass: HomeAssistant, id_: str, nome: str):
    """Usuario do HA so desta caixinha: login no Mosquitto (o app do HA aceita usuarios do HA) e o token do
    painel Casa. Removido junto com a integracao."""
    usuario = f"caixinha_{id_}"
    senha = secrets.token_urlsafe(24)
    prov = auth_ha.async_get_provider(hass)
    try:
        await prov.async_add_auth(usuario, senha)
    except auth_ha.InvalidUser:  # ja existia (pareou de novo): senha nova
        await prov.async_change_password(usuario, senha)
    cred = await prov.async_get_or_create_credentials({"username": usuario})
    user = await hass.auth.async_get_user_by_credentials(cred)
    if user is None:
        user = await hass.auth.async_create_user(f"Caixinha {nome}", group_ids=[GROUP_ID_USER])
        await hass.auth.async_link_user(user, cred)
    for rt in list(user.refresh_tokens.values()):  # tokens de um pareamento anterior
        if rt.token_type == TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN:
            r = hass.auth.async_remove_refresh_token(rt)
            if inspect.isawaitable(r):  # (era corrotina em versoes antigas do HA)
                await r
    rt = await hass.auth.async_create_refresh_token(
        user, client_name=f"Caixinha {nome} ({id_})", token_type=TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN,
        access_token_expiration=timedelta(days=3650))
    return usuario, senha, hass.auth.async_create_access_token(rt)


async def cria_mpd(hass: HomeAssistant, host: str, nome: str) -> None:
    """O player MPD da caixinha no HA, com o nome dela (o MPD do HA chamaria todos de "Music Player Daemon").
    Se ja existe um MPD para este IP (configurado a mao, talvez com outro nome), fica como esta."""
    for e in hass.config_entries.async_entries("mpd"):
        if e.data.get(CONF_HOST) == host:
            return
    try:
        r = await hass.config_entries.flow.async_init("mpd", context={"source": SOURCE_USER})
        if r.get("type") == "form":
            r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_HOST: host, "port": MPD_PORTA})
        entrada = r.get("result")
        if entrada is None:
            return
        hass.config_entries.async_update_entry(entrada, title=nome)
        await hass.config_entries.async_wait_component(entrada)
        dr, er = device_registry.async_get(hass), entity_registry.async_get(hass)
        for d in device_registry.async_entries_for_config_entry(dr, entrada.entry_id):
            dr.async_update_device(d.id, name_by_user=nome)
        alvo = f"media_player.{slugify(nome)}"
        for ent in entity_registry.async_entries_for_config_entry(er, entrada.entry_id):
            if ent.domain == "media_player" and ent.entity_id != alvo and er.async_get(alvo) is None:
                er.async_update_entity(ent.entity_id, new_entity_id=alvo)
    except Exception as err:  # noqa: BLE001 - o MPD e um extra: nao derruba o pareamento
        _LOGGER.warning("Caixinha: nao consegui adicionar o MPD de %s: %s", host, err)


class CaixinhaFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self.host: str = ""
        self.info: dict[str, Any] = {}

    async def _le_info(self, host: str) -> dict:
        self.host = host
        self.info = await api.info(self.hass, host)
        await self.async_set_unique_id(self.info["id"])
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        self.context["title_placeholders"] = {"nome": self.info.get("nome", "Caixinha")}
        return self.info

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        try:
            await self._le_info(str(discovery_info.host))
        except (aiohttp.ClientError, TimeoutError, KeyError):
            return self.async_abort(reason="nao_responde")
        return await self.async_step_confirmar()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        erros = {}
        if user_input is not None:
            try:
                await self._le_info(user_input[CONF_HOST].strip())
                return await self.async_step_confirmar()
            except (aiohttp.ClientError, TimeoutError, KeyError):
                erros["base"] = "nao_responde"
        return self.async_show_form(step_id="user", data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
                                    errors=erros)

    async def async_step_confirmar(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        erros = {}
        if user_input is not None:
            try:
                await api.pede_codigo(self.hass, self.host)
                return await self.async_step_codigo()
            except (aiohttp.ClientError, TimeoutError):
                erros["base"] = "nao_responde"
        return self.async_show_form(step_id="confirmar", errors=erros,
                                    description_placeholders={"nome": self.info.get("nome", "Caixinha"),
                                                              "host": self.host})

    async def async_step_codigo(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        erros = {}
        if user_input is not None:
            id_, nome = self.info["id"], self.info.get("nome", "Caixinha")
            m_host, m_porta = await _broker(self.hass)
            m_user, m_senha = user_input.get("mqtt_usuario", "").strip(), user_input.get("mqtt_senha", "")
            usuario, senha, token = await cria_usuario(self.hass, id_, nome)
            if not m_user:  # broker do app Mosquitto do HA: entra com o usuario do HA criado agora
                m_user, m_senha = usuario, senha
            dados = {"codigo": user_input["codigo"].strip(),
                     "mqtt": {"host": m_host, "port": m_porta, "user": m_user, "pass": m_senha},
                     "ha": {"url": await _url_do_ha(self.hass), "token": token}}
            try:
                r = await api.configura(self.hass, self.host, dados)
            except api.CodigoErrado:
                erros["codigo"] = "codigo_errado"
            except (aiohttp.ClientError, TimeoutError):
                erros["base"] = "nao_responde"
            else:
                await cria_mpd(self.hass, self.host, nome)
                return self.async_create_entry(title=nome, data={
                    CONF_HOST: self.host, CONF_ID: id_, CONF_NODE: r.get("node") or self.info.get("node"),
                    CONF_USUARIO: usuario})
        return self.async_show_form(
            step_id="codigo", errors=erros,
            data_schema=vol.Schema({vol.Required("codigo"): str,
                                    vol.Optional("mqtt_usuario", default=""): str,
                                    vol.Optional("mqtt_senha", default=""): str}),
            description_placeholders={"nome": self.info.get("nome", "Caixinha")})

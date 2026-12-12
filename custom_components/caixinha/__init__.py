"""Caixinha multimidia no Home Assistant.

As entidades (volume, saida de audio, Bluetooth, tocando agora...) vem por MQTT discovery, publicadas pela
propria caixinha. Esta integracao configura a caixinha nova (config_flow) e oferece as acoes que antes eram
scripts feitos a mao, agora para qualquer caixinha:
  caixinha.tocar, caixinha.abrir_app, caixinha.trocar_saida, caixinha.midia
"""
from __future__ import annotations

import logging
from datetime import timedelta

import voluptuous as vol

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval

from . import api
from .const import ACOES_MIDIA, APPS, CONF_NODE, CONF_USUARIO, DOMAIN

_LOGGER = logging.getLogger(__name__)
CAMPO = "caixinha"  # config entry da caixinha (opcional se so tem uma)

SCHEMAS = {
    "tocar": vol.Schema({vol.Optional(CAMPO): cv.string, vol.Required("busca"): cv.string}),
    "abrir_app": vol.Schema({vol.Optional(CAMPO): cv.string, vol.Required("app"): cv.string}),
    "trocar_saida": vol.Schema({vol.Optional(CAMPO): cv.string, vol.Required("saida"): cv.string}),
    "midia": vol.Schema({vol.Optional(CAMPO): cv.string, vol.Required("acao"): vol.In(ACOES_MIDIA),
                         vol.Optional("valor"): vol.Coerce(float)}),
}


def _node(hass: HomeAssistant, call: ServiceCall) -> str:
    entradas = [e for e in hass.config_entries.async_entries(DOMAIN) if not e.disabled_by]
    alvo = call.data.get(CAMPO)
    if alvo:
        for e in entradas:  # id da config entry ou nome da caixinha
            if alvo in (e.entry_id, e.title) or alvo.casefold() == e.title.casefold():
                return e.data[CONF_NODE]
        raise ServiceValidationError(f"Caixinha não encontrada: {alvo}")
    if len(entradas) == 1:
        return entradas[0].data[CONF_NODE]
    raise ServiceValidationError("Tem mais de uma caixinha: escolha qual no campo 'caixinha'")


def _volume_atual(hass: HomeAssistant, node: str) -> float:
    ent = er.async_get(hass).async_get_entity_id("number", "mqtt", f"{node}_volume")
    st = hass.states.get(ent) if ent else None
    try:
        return float(st.state) if st else 50.0
    except ValueError:
        return 50.0


async def _registra_acoes(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, "tocar"):
        return

    async def pub(node: str, topico: str, payload) -> None:
        await mqtt.async_publish(hass, f"caixinha/{node}/{topico}", str(payload))

    async def tocar(call: ServiceCall) -> None:
        await pub(_node(hass, call), "ytmusic/pedir", call.data["busca"])

    async def abrir_app(call: ServiceCall) -> None:
        await pub(_node(hass, call), "app/abrir", call.data["app"])

    async def trocar_saida(call: ServiceCall) -> None:
        await pub(_node(hass, call), "saida/set", call.data["saida"])

    async def midia(call: ServiceCall) -> None:
        node, acao, valor = _node(hass, call), call.data["acao"], call.data.get("valor")
        if acao in ("pausar", "continuar", "tocar_pausar", "proxima", "anterior"):
            metodo = {"pausar": "Pause", "continuar": "Play", "tocar_pausar": "PlayPause",
                      "proxima": "Next", "anterior": "Previous"}[acao]
            await pub(node, "midia/set", metodo)
            return
        if acao == "volume":
            alvo = valor if valor is not None else 50
        else:
            passo = valor or 10
            alvo = _volume_atual(hass, node) + (passo if acao == "aumentar" else -passo)
        await pub(node, "volume/set", int(max(0, min(100, alvo))))

    for nome, fn in (("tocar", tocar), ("abrir_app", abrir_app), ("trocar_saida", trocar_saida), ("midia", midia)):
        hass.services.async_register(DOMAIN, nome, fn, schema=SCHEMAS[nome])


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await _registra_acoes(hass)

    async def atualiza_nome(_agora=None) -> None:
        """Renomeou na caixinha (Ajustes > Sobre): o titulo daqui acompanha."""
        try:
            info = await api.info(hass, entry.data[CONF_HOST])
        except Exception:  # noqa: BLE001 - desligada / fora da rede
            return
        nome = info.get("nome")
        if nome and nome != entry.title:
            hass.config_entries.async_update_entry(entry, title=nome)

    await atualiza_nome()
    entry.async_on_unload(async_track_time_interval(hass, atualiza_nome, timedelta(minutes=5)))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if len(hass.config_entries.async_entries(DOMAIN)) <= 1:
        for nome in SCHEMAS:
            hass.services.async_remove(DOMAIN, nome)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Caixinha removida: some o usuario do HA criado para ela (login do MQTT e token do painel Casa)."""
    from homeassistant.auth.providers import homeassistant as auth_ha
    usuario = entry.data.get(CONF_USUARIO)
    if not usuario:
        return
    prov = auth_ha.async_get_provider(hass)
    try:
        cred = await prov.async_get_or_create_credentials({"username": usuario})
        user = await hass.auth.async_get_user_by_credentials(cred)
        await prov.async_remove_auth(usuario)
        if user is not None:
            await hass.auth.async_remove_user(user)
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("Caixinha: nao consegui remover o usuario %s: %s", usuario, err)

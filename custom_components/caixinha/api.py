"""Conversa com a caixinha pela rede (porta 8096)."""
from __future__ import annotations

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import PORTA


class CodigoErrado(Exception):
    """A caixinha recusou o codigo (errado ou vencido)."""


async def _pede(hass: HomeAssistant, metodo: str, host: str, caminho: str, dados: dict | None = None) -> dict:
    sessao = async_get_clientsession(hass)
    url = f"http://{host}:{PORTA}{caminho}"
    async with sessao.request(metodo, url, json=dados, timeout=aiohttp.ClientTimeout(total=10)) as r:
        corpo = await r.json(content_type=None)
        if r.status == 403:
            raise CodigoErrado(corpo.get("erro") if isinstance(corpo, dict) else "")
        r.raise_for_status()
        return corpo


async def info(hass: HomeAssistant, host: str) -> dict:
    return await _pede(hass, "GET", host, "/ha/info")


async def pede_codigo(hass: HomeAssistant, host: str) -> None:
    await _pede(hass, "POST", host, "/ha/codigo", {})


async def configura(hass: HomeAssistant, host: str, dados: dict) -> dict:
    return await _pede(hass, "POST", host, "/ha/configurar", dados)

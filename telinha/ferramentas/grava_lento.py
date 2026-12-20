#!/usr/bin/env python3
"""
Gravacao "teimosa" para placas com USB fraco (CH340 em hub, cabo fino): uma conexao so com o
bootloader da ROM, pedacos de 64 KB conferidos por MD5 e repetidos se falharem, sem fechar a porta
(fechar/reabrir a porta reinicia a placa). Entre em modo de gravacao (BOOT + RST) quando pedir.

Uso: python grava_lento.py COM5 <pasta com arquivos XXXXXXXX.bin (endereco em hex)>
Use o python do PlatformIO ou tenha `esptool` instalado (pip install esptool).
"""
import hashlib
import os
import sys
import time

sys.path.insert(0, os.path.expanduser("~/.platformio/packages/tool-esptoolpy"))
import esptool  # noqa: E402
from esptool.cmds import detect_chip  # noqa: E402


def conecta(porta):
    print("Esperando a placa em modo de gravacao (BOOT + RST)...", flush=True)
    esp = detect_chip(porta, 115200, "default_reset", connect_attempts=0)
    print("Conectado:", esp.get_chip_description(), flush=True)
    prepara(esp)
    return esp


def prepara(esp):
    """Sem o stub, a ROM precisa ser mandada ligar a flash SPI (o esptool faz isso com --no-stub)."""
    esp.flash_spi_attach(0)
    esp.flash_set_parameters(4 * 1024 * 1024)


def grava(esp, endereco, dados):
    blk = esp.FLASH_WRITE_SIZE
    n = (len(dados) + blk - 1) // blk
    esp.flash_begin(len(dados), endereco)
    for seq in range(n):
        b = dados[seq * blk:(seq + 1) * blk]
        b += b"\xff" * (blk - len(b))
        esp.flash_block(b, seq)
    md5 = esp.flash_md5sum(endereco, len(dados))
    if md5 != hashlib.md5(dados).hexdigest():
        raise esptool.FatalError("MD5 nao confere")


def main():
    porta, pasta = sys.argv[1], sys.argv[2]
    pedacos = sorted(f for f in os.listdir(pasta) if f.endswith(".bin") and len(f) == 12)
    esp = conecta(porta)
    for i, f in enumerate(pedacos, 1):
        end = int(f[:8], 16)
        dados = open(os.path.join(pasta, f), "rb").read()
        for t in range(1, 30):
            try:
                grava(esp, end, dados)
                print(f"ok {i}/{len(pedacos)} 0x{end:06x}", flush=True)
                break
            except Exception as e:  # noqa: BLE001
                print(f"falhou 0x{end:06x} (tentativa {t}): {e}", flush=True)
                time.sleep(0.5)
                try:  # tenta voltar a falar com a ROM sem reiniciar a placa
                    esp.connect("no_reset", attempts=3)
                except Exception:  # noqa: BLE001
                    print("PRECISA BOOT+RST", flush=True)
                    esp.connect("default_reset", attempts=0)
                prepara(esp)
        else:
            sys.exit("PAROU")
    esp.hard_reset()
    print("FIM", flush=True)


if __name__ == "__main__":
    main()

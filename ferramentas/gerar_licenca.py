#!/usr/bin/env python3
# WMusic Rack — gerador de licença no computador (o mesmo do celular).
# Precisa do arquivo chave_privada.txt na mesma pasta (NUNCA mande para ninguém nem suba no GitHub).
import os, sys, random
sys.path.insert (0, os.path.dirname (os.path.abspath (__file__)))
import licenca_formato as lf, ed25519_puro as ed

pasta = os.path.dirname (os.path.abspath (__file__))
semente = bytes.fromhex (open (os.path.join (pasta, "chave_privada.txt")).read().strip())
nome = input ("Nome do comprador: ").strip()
print ("Sistema: 1 = Windows   2 = Mac   3 = Windows + Mac")
plat = {"1": lf.WIN, "2": lf.MAC, "3": lf.WIN | lf.MAC}[input ("> ").strip()]
cods = input ("Código do computador (opcional; até 2 separados por espaço; Enter = qualquer computador): ").split()
numero = random.randint (100000, 999999)
serial = lf.montar (semente, nome, plat, numero, cods)
info = lf.ler (ed.public_key (semente), serial)
print ("\nLicença nº %d para %s (%s):\n\n%s\n" % (numero, info["nome"], {1: "Windows", 2: "Mac", 3: "Windows + Mac"}[plat], serial))

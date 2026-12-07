# Dicionários do corretor ortográfico

Esta pasta contém o dicionário Hunspell em português do Brasil usado pelo
Spylls:

- `pt_BR.dic`
- `pt_BR.aff`

Origem: repositório de dicionários do LibreOffice (projeto VERO), pasta
`pt_BR`: https://github.com/LibreOffice/dictionaries. Licença LGPLv3 / MPL;
autoria e termos em `README_pt_BR.txt`.

Para outro idioma, coloque o par `.dic`/`.aff` aqui (por exemplo `en_US.dic` e
`en_US.aff`); ele aparece automaticamente em Configurações. Os arquivos também
são incluídos no executável gerado pelo PyInstaller. O dicionário é carregado
em segundo plano (alguns segundos) para não atrasar a abertura da janela.

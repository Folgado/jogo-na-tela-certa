# Política de privacidade — Jogo na Tela Certa

*[Read in English](PRIVACY.md)*

**Resumo: o programa não coleta, não envia e não vende nenhum dado.**

- **O que fica salvo:** só no seu computador, em `%LOCALAPPDATA%\JogoNaTelaCerta`, em arquivos legíveis: `config.json`
  (suas configurações), `perfis.json` (seus jogos: nome, número da Steam ou o caminho do arquivo que você escolheu, a tela
  e como saber que o jogo fechou), `layout_pendente.json` (o layout das telas guardado antes de um jogo, apagado quando as
  telas voltam) e `log.txt` (eventos técnicos, só com nomes de jogos e de monitores).
- **Internet:** o programa só conversa com o próprio repositório no GitHub (pelo `git`) quando você pede para atualizar,
  ou se você ligar "Procurar versão nova ao abrir".
- **O que ele olha:** a lista de *nomes* dos programas abertos, só enquanto um jogo que você abriu por ele está aberto, para
  saber quando o jogo fechou. Ele nunca abre, lê ou altera outros programas.
- **Sem contas, sem telemetria, sem anúncios, sem rastreamento.**
- **Página de apoio:** só copia a chave Pix quando você clica no botão.

Para apagar tudo, apague a pasta do programa (`%LOCALAPPDATA%\Programs\JogoNaTelaCerta`), a pasta de dados acima e os
atalhos "Jogo na Tela Certa" e "(tela certa)".

Dúvidas: abra uma *issue* no repositório do projeto no GitHub.

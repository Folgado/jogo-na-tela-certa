# 🎮 Jogo na Tela Certa

**Faz cada jogo abrir no monitor que você escolher e devolve suas telas como estavam quando o jogo fecha. Grátis, simples, sem coleta de dados.**

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green) ![Grátis](https://img.shields.io/badge/pre%C3%A7o-gr%C3%A1tis-brightgreen)

*[Read in English](README.md)* · **[Instalar](#instalar)** · **[Tutoriais em português](https://pcsemdordecabeca.blogspot.com)** · **[Apoiar com Pix](#apoie)**

### Resolve problemas como

- "Jogo abrindo no monitor errado / na segunda tela."
- "Como fazer o jogo abrir no monitor principal?"
- "Jogo da Steam abre na TV em vez do monitor."
- "Jogo em tela cheia vai para o outro monitor."
- "Toda vez preciso trocar o monitor principal antes de jogar e destrocar depois."

### O que ele faz

O Windows não tem a opção "abrir este jogo nesta tela", e cada jogo tem um truque diferente (ou nenhum). O jeito que funciona na maioria dos jogos é **tornar a tela certa a principal antes de abrir o jogo e voltar depois**. O Jogo na Tela Certa faz isso sozinho:

1. 💾 **Guarda** como suas telas estão agora (qual é a principal, posições, resolução).
2. 🖥 **Torna a tela escolhida a principal só enquanto o jogo estiver aberto** (ou, para jogos teimosos, **desliga as outras** nesse tempo).
3. ▶ **Abre o jogo** (Steam, Epic, GOG, app Xbox, emuladores, qualquer `.exe` ou atalho).
4. 👀 **Espera o jogo fechar** — só olhando o nome do programa na lista do Windows.
5. ↩ **Devolve as telas como estavam**: a sua tela principal de antes volta a ser a principal e as telas desligadas voltam a ligar. Ele avisa: "Suas telas voltaram como estavam".

Mais:

- 🔢 **Identificar** mostra um número grande em cada tela, para você saber qual é qual.
- 🧪 **Testar** aplica as telas por 15 segundos sem abrir o jogo — se você não clicar em **Manter**, tudo volta sozinho (igual ao Windows quando você troca a resolução).
- 🖱 **Atalho na área de trabalho para cada jogo** ("Elden Ring (tela certa)"): dois cliques e pronto, sem abrir a janela do programa.
- 🛟 **Sempre dá para voltar**: botão **"Restaurar minhas telas agora"** na janela e perto do relógio. Se o programa ou o PC desligar no meio do jogo, ele oferece restaurar na próxima vez que abrir.
- Em inglês e português (Brasil).

> Windows 10/11 · Python 3.10+ (só biblioteca padrão) · Licença MIT · Sem coleta de dados · Não precisa de administrador

## Instalar

**Jeito fácil:** baixe [`Instalar-Jogo-na-Tela-Certa.cmd`](Instalar-Jogo-na-Tela-Certa.cmd) e dê dois cliques. Ele:

1. confere o Python e o Git (e oferece instalar pelo `winget` se faltarem);
2. baixa o programa para `%LOCALAPPDATA%\Programs\JogoNaTelaCerta`;
3. cria os atalhos (área de trabalho + Menu Iniciar) e abre o programa. Ele **não** inicia com o Windows (dá para ligar em Configurações).

**Manual:**

```powershell
git clone https://github.com/Folgado/jogo-na-tela-certa.git
cd jogo-na-tela-certa
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Ou só rodar, sem atalhos: `pythonw jogo_na_tela_certa.pyw`. O programa abre em inglês; para português, vá em ⚙ Settings › Language › Português (Brasil).

### Atualizar

Clique em **⟳ Atualizar programa** (canto inferior esquerdo). Ele faz `git pull` e reinicia. Se você ligar "Procurar versão nova ao abrir" em Configurações, uma faixa amarela aparece quando há versão nova.

## Usar

Primeira vez: abra o programa → **Minhas telas** → **Identificar** → **Meus jogos** → adicione um jogo → escolha a tela → **Testar** → **Jogar**. Na primeira partida, o programa pergunta qual dos programas que abriram é o jogo (para saber quando ele fechar). Depois, crie o atalho na área de trabalho.

| Página | O que dá para fazer |
|---|---|
| 🏠 Início | Quantas telas você tem e qual é a principal agora, seus jogos com ▶ Jogar e um aviso se as telas não foram restauradas da última vez. |
| 🖥 Minhas telas | Nome de cada tela, resolução, Hz e qual é a principal (★). Botão **Identificar**. |
| 🎮 Meus jogos | Adicionar jogo (Steam ou outro), editar, 🧪 testar (15 s), criar atalho na área de trabalho, remover. |
| ⚙ Configurações | Idioma, atalho do programa, iniciar com o Windows (opcional), atualizações, pasta de dados. |
| 💜 Apoiar o projeto | Chave Pix e outras formas de ajudar. |

## Perguntas frequentes

**Funciona com jogos que têm anticheat?** Sim. Do jeito padrão, o programa não toca no jogo: não abre o processo, não lê memória, não injeta nada e não mexe nos arquivos dele. Ele só troca a tela principal do Windows (como você faria em Configurações) e olha o **nome** do programa na lista de programas abertos. A única exceção é a opção **"Mover a janela do jogo"**, que vem desligada: ela move a janela do jogo (como arrastar com o mouse), então **não use essa opção em jogos online com anticheat**.

**Precisa de administrador?** Não. Nada no programa pede administrador.

**E se as telas não voltarem?** Clique em **"Restaurar minhas telas agora"** (na janela ou no ícone perto do relógio). Se o programa ou o PC fechou no meio, é só abrir o programa de novo: ele avisa e oferece restaurar.

**Funciona com Epic, GOG, app Xbox, emuladores?** Sim. Em **Meus jogos › Adicionar outro jogo**, escolha o `.exe` do jogo ou o atalho que o próprio launcher cria na área de trabalho (`.lnk` ou `.url`).

**O jogo ainda abriu na tela errada.** Alguns jogos (muitos feitos em Unity) lembram sozinhos a última tela e ignoram a tela principal. Edite o jogo e ligue **"Mover a janela do jogo para esta tela depois que ele abrir"** (só em jogos sem anticheat) ou **"Desligar as outras telas enquanto o jogo estiver aberto"**. Vale também conferir as configurações de vídeo do próprio jogo.

**Como ele sabe que o jogo fechou?** Na primeira vez, ele mostra os programas que abriram junto com o jogo (ex.: `eldenring.exe`) e você clica no certo. Daí para frente, quando esse programa some da lista, ele devolve as telas em poucos segundos. Se preferir, escolha "Só quando eu clicar em Restaurar".

**É grátis mesmo?** Sim. Sem anúncios, sem versão paga e sem coleta de dados.

**Mais dúvidas e passo a passo:** veja os [tutoriais em português](https://pcsemdordecabeca.blogspot.com).

## Privacidade

- Nada é enviado para a internet. A única conexão é o `git` deste repositório quando você pede para atualizar (ou liga a procura de versão nova).
- Os dados ficam em `%LOCALAPPDATA%\JogoNaTelaCerta`, em arquivos legíveis: configurações, seus jogos e o layout das telas guardado antes de cada jogo. Veja [PRIVACIDADE.md](PRIVACIDADE.md).

## Segurança

- Nunca pede administrador, nunca executa comandos pelo shell e chama as ferramentas do Windows pelo caminho completo.
- Toda mudança tem volta: o layout original é guardado antes de qualquer mudança, e o teste de 15 segundos desfaz sozinho se você não confirmar.
- Achou uma vulnerabilidade? Veja [SECURITY.md](SECURITY.md).

## Apoie

O Jogo na Tela Certa é gratuito. Se ele facilita o seu dia, considere apoiar o desenvolvimento:

- 💠 **Pix** (chave aleatória): `8fdf6d27-f792-4caf-8461-f8955889804c` — a mesma chave aparece na página **💜 Apoiar o projeto**, dentro do programa.
- ⭐ Dê uma estrela no repositório: ajuda outras pessoas a encontrarem o programa.
- 📣 Indique para amigos que jogam com dois monitores (ou monitor + TV).

Do mesmo autor: [🎛 Central de Dispositivos](https://github.com/Folgado/central-de-dispositivos) — controles, som e monitores do Windows num lugar só · [🗂 Tela Arrumada](https://github.com/Folgado/tela-arrumada) — devolve os ícones da área de trabalho ao lugar depois de jogar.

## Licença

[MIT](LICENSE) — use, modifique e distribua à vontade.

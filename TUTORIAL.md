<p align="center">
  <img src="assets/logo.png" width="96" alt="Roblox Sniper 45s logo">
</p>

<h1 align="center">Tutorial — Roblox Sniper 45s</h1>

<p align="center">
  Guia completo para achar usernames livres no Roblox.<br>
  <b>by 45s</b> · Roblox: <a href="https://www.roblox.com/users/10941553896/profile">@desnorte</a>
</p>

---

## Sumário

1. [Baixar e abrir](#1-baixar-e-abrir)
2. [Conhecendo a tela](#2-conhecendo-a-tela)
3. [Modo Aleatório](#3-modo-aleatório)
4. [Modo Padrão](#4-modo-padrão)
5. [Modo Palavras](#5-modo-palavras)
6. [Modo Lista TXT](#6-modo-lista-txt)
7. [Iniciar, pausar e parar](#7-iniciar-pausar-e-parar)
8. [Entendendo os resultados](#8-entendendo-os-resultados)
9. [Configurações](#9-configurações)
10. [Avisos no Discord](#10-avisos-no-discord)
11. [Pegando o username no Roblox](#11-pegando-o-username-no-roblox)
12. [Dúvidas comuns](#12-dúvidas-comuns)

---

## 1. Baixar e abrir

1. Entre em [Releases](https://github.com/marcorpkz/Username-Sniper-454s/releases/latest).
2. Em **Assets**, baixe o arquivo `Roblox Sniper 45s.exe`.
3. Coloque o `.exe` numa pasta só dele (ex.: `Documentos\Roblox Sniper`). O app cria os arquivos `validos.txt` e `config.json` na mesma pasta.
4. Dê dois cliques para abrir. Não precisa instalar nada.

> **O Windows mostrou "O Windows protegeu o computador"?**
> Isso acontece porque o `.exe` não tem assinatura digital — ela é paga, então é comum em apps pequenos.
> Clique em **Mais informações** → **Executar assim mesmo**. O código completo está aberto neste repositório.

Prefere rodar pelo Python? Veja [Run from source](README.md#run-from-source) no README.

---

## 2. Conhecendo a tela

![Painel](docs/screenshot-dashboard.png)

| Parte | O que faz |
|---|---|
| **Barra lateral (esquerda)** | Escolhe a **origem** dos nomes (Aleatório, Padrão, Palavras ou Lista TXT) e as opções de cada uma. Embaixo ficam os botões **Iniciar**, **Pausar** e **Parar**. |
| **Cartões do topo** | **Disponíveis**, **Checados**, **Em uso** (inclui censurados e bloqueados) e **Erros** (rate limits). |
| **Alvo atual** | O nome que está sendo checado agora, tentativas por segundo, tempo de busca e taxa de acerto. |
| **Feed ao vivo** | Cada checagem aparece aqui com horário e resultado. |
| **Capturas** | Os nomes livres que você achou. Ficam salvos mesmo depois de fechar o app. |
| **⚙ Configurações** | Idioma, intervalo, som, notificações e Discord. |

---

## 3. Modo Aleatório

Gera nomes aleatórios do tamanho que você escolher. É o modo mais simples.

1. Em **Origem**, escolha **ALEATÓRIO**.
2. Em **Tamanho**, arraste a barra (de 3 a 20 caracteres).
3. Em **Caracteres**, escolha o que pode aparecer no nome:

| Botão | Significa | Exemplo |
|---|---|---|
| `a-z` | Só letras | `kfqo` |
| `0-9` | Só números | `4821` |
| `a-z 0-9` | Letras + números | `x7b2` |
| `a-z _` | Letras + `_` | `ab_c` |
| `0-9 _` | Números + `_` | `12_4` |
| `a-z 0-9 _` | Tudo | `q7_x` |

4. *(Opcional)* Ligue **Nomes pronunciáveis** para alternar consoante e vogal (`kavo`, `ribu`, `mezo`). Só funciona com letras.
5. A **Prévia** mostra um exemplo do que vai ser gerado.

> 💡 **Dica:** nomes de 3 e 4 caracteres quase todos já foram pegos. Com 5 ou 6 caracteres, ou com **Nomes pronunciáveis**, a chance de achar algo bom é bem maior.

O app nunca checa o mesmo nome duas vezes na mesma busca.

---

## 4. Modo Padrão

Você monta o formato do nome com símbolos. Ótimo para nomes com estilo definido.

1. Em **Origem**, escolha **PADRÃO**.
2. Digite o padrão no campo (de 3 a 20 caracteres).

| Símbolo | Vira |
|---|---|
| `?` | qualquer letra |
| `#` | qualquer número |
| `*` | letra ou número |
| `C` | consoante |
| `V` | vogal |
| qualquer outra coisa | fica como você digitou |

**Exemplos:**

| Padrão | Gera nomes tipo |
|---|---|
| `CVCV` | `kavo`, `lumi`, `pexa` |
| `x?x?` | `xaxb`, `xkxe` |
| `CVCV##` | `kavo12`, `rimu07` |
| `?_?` | `a_b`, `k_z` |
| `the??` | `theab`, `thezo` |

O app mostra quantos nomes o padrão pode gerar. Quando todos forem checados, ele avisa e para sozinho.

> ⚠️ O `_` só pode aparecer **uma vez** e **nunca no começo ou no fim** — é regra do Roblox.

---

## 5. Modo Palavras

Usa palavras reais em inglês e/ou português.

![Modo Palavras](docs/screenshot-palavras.png)

1. Em **Origem**, escolha **PALAVRAS**.
2. Em **Lista de palavras**, escolha **English**, **Português** ou **As duas**.
3. Em **Tamanho**, ajuste o **MÍN** e o **MÁX** de caracteres.
4. Em **Variação**, escolha o formato:

| Botão | Formato | Exemplo |
|---|---|---|
| `abc` | Só a palavra | `fillet` |
| `abc1` | Palavra + 1 número | `fillet7` |
| `abc12` | Palavra + 2 números | `fillet91` |
| `abc_1` | Palavra + `_` + número | `fillet_4` |
| `abcxyz` | Duas palavras juntas | `firecat` |
| `abc_xyz` | Duas palavras com `_` | `fire_cat` |

O tamanho vale para o nome **final** (com números e `_` incluídos). Embaixo aparece quantos nomes dá para gerar.

> 💡 **Dica:** palavras sozinhas (`abc`) quase sempre estão em uso. As variações com números ou duas palavras têm muito mais chance.

---

## 6. Modo Lista TXT

Checa uma lista sua, linha por linha.

1. Crie um arquivo `.txt` com **um username por linha**:
   ```
   kavo
   ribu_7
   desnorte2
   ```
2. Em **Origem**, escolha **LISTA TXT**.
3. Clique em **ESCOLHER ARQUIVO .TXT** e selecione o arquivo.
4. O app mostra quantos nomes estão prontos e pula sozinho:
   - nomes **duplicados**;
   - nomes **fora das regras do Roblox** (tamanho errado, caractere proibido, `_` sobrando etc.).
5. Clique em **CHECAR LISTA**. Quando a lista acabar, a checagem para sozinha.

**Regras do Roblox para usernames:**
- de 3 a 20 caracteres;
- só letras, números e `_`;
- no máximo um `_`, e nunca no começo nem no fim;
- maiúscula e minúscula são iguais (`abc` = `ABC`).

---

## 7. Iniciar, pausar e parar

| Botão | O que faz |
|---|---|
| **▶ INICIAR BUSCA** / **▶ CHECAR LISTA** | Começa a checagem. As opções da barra lateral ficam travadas enquanto roda. |
| **Ⅱ PAUSAR** / **▶ CONTINUAR** | Pausa e retoma do mesmo ponto. |
| **■ PARAR** | Encerra a busca. |

O status no canto superior direito mostra **PARADO**, **RODANDO** ou **PAUSADO**.

---

## 8. Entendendo os resultados

Cada linha do **Feed ao vivo** tem um destes resultados:

| Resultado | Significado |
|---|---|
| 🟢 **LIVRE** | O nome está disponível! Vai para **Capturas** e para o `validos.txt`. |
| ⚪ **EM USO** | Alguém já tem esse nome. |
| 🟠 **CENSURADO** | O filtro do Roblox não aceita o nome. |
| 🔵 **BLOQUEADO** | O Roblox recusou por outro motivo — o motivo aparece do lado (ex.: parece informação pessoal). |
| 🟡 **RATE LIMIT** | O Roblox pediu para ir mais devagar. O app espera 30 segundos e tenta **o mesmo nome** de novo, sozinho. |
| 🔴 **ERRO** | Falha de conexão. Confira sua internet. |

**Capturas:**
- **Dois cliques** num nome copiam ele.
- **COPIAR** copia o nome selecionado; **COPIAR TODOS** copia a lista inteira.
- **LIMPAR TUDO** apaga as capturas **e** esvazia o `validos.txt` (pede confirmação).
- **ABRIR ARQUIVO ↗** (embaixo da barra lateral) abre o `validos.txt`.

Quando acha um nome livre, o app também toca um som e mostra uma notificação do Windows (dá para desligar nas configurações).

---

## 9. Configurações

Clique em **⚙ CONFIGURAÇÕES** no topo.

![Configurações](docs/screenshot-settings.png)

| Opção | O que faz |
|---|---|
| **Idioma** | Português ou English. O app reinicia para trocar. |
| **Intervalo entre checagens** | De 1 a 10 segundos (padrão: 2 s). Menor = mais rápido, mas o Roblox limita com mais frequência. Dá para mudar até com a busca rodando. |
| **Tocar um som** | Som quando achar um nome. |
| **Notificação do Windows** | Aviso no canto da tela quando achar um nome. |
| **Procurar nova versão** | Ao abrir, o app verifica se saiu versão nova. Se saiu, aparece um botão **⬆ vX.X.X DISPONÍVEL** no topo. |
| **Webhook do Discord** | Veja a próxima seção. |

Clique em **SALVAR**. Tudo fica guardado no `config.json`.

> 💡 **Dica:** se aparecer muito **RATE LIMIT** no feed, aumente o intervalo para 3 ou 4 segundos. No fim das contas fica mais rápido do que ficar esperando 30 s toda hora.

---

## 10. Avisos no Discord

Receba uma mensagem num canal do seu servidor toda vez que o app achar um nome livre — útil para deixar rodando e ver pelo celular.

1. No Discord, abra as **Configurações do servidor** → **Integrações** → **Webhooks**.
2. Clique em **Novo webhook**, escolha o canal e clique em **Copiar URL do webhook**.
3. No app, abra **⚙ CONFIGURAÇÕES** e cole a URL em **Webhook do Discord**.
4. Clique em **ENVIAR TESTE** — uma mensagem deve aparecer no canal.
5. Clique em **SALVAR**.

Para desligar, apague a URL e salve.

> 🔒 Não compartilhe a URL do webhook: qualquer pessoa com ela consegue mandar mensagens no seu canal.

---

## 11. Pegando o username no Roblox

O app só **consulta** se o nome está livre — ele **não** cria contas nem troca seu nome.

Para usar o nome que você achou:

- **Conta nova:** coloque o nome na tela de cadastro do Roblox.
- **Conta que você já tem:** em [roblox.com](https://www.roblox.com), vá em **Configurações** → **Informações da conta** → ícone de lápis do **Nome de usuário**. Trocar o username custa **1000 Robux**.

> ⚡ Seja rápido: um nome livre agora pode ser pego por outra pessoa a qualquer momento.

---

## 12. Dúvidas comuns

**O app achou um nome "livre", mas o Roblox não deixou usar.**
O nome pode ter sido pego entre a checagem e a sua tentativa, ou o Roblox pode ter regras extras na hora de criar a conta. Tente o próximo da lista.

**Aparece "Todos os nomes possíveis com essas configurações já foram checados".**
Você esgotou as combinações daquele tamanho, padrão ou lista. Mude o tamanho, os caracteres, o padrão ou a variação.

**Fica dando RATE LIMIT o tempo todo.**
Aumente o intervalo nas configurações. Evite também abrir o app duas vezes ao mesmo tempo.

**Onde ficam os nomes que achei?**
No `validos.txt`, na mesma pasta do `.exe`. Use o botão **ABRIR ARQUIVO ↗**.

**O antivírus apagou o `.exe`.**
É um falso positivo comum em apps feitos com PyInstaller. Você pode restaurar pelo antivírus ou rodar pelo código-fonte com Python (veja o [README](README.md#run-from-source)).

**Como atualizar?**
Quando o botão **⬆ DISPONÍVEL** aparecer, clique nele, baixe o `.exe` novo e substitua o antigo. Mantenha `validos.txt` e `config.json` na pasta para não perder nada.

---

<p align="center">
  Achou um bug ou tem uma ideia? Abra uma <a href="https://github.com/marcorpkz/Username-Sniper-454s/issues">issue</a>.<br>
  <i>Roblox Sniper 45s — feito por 45s · <a href="https://www.roblox.com/users/10941553896/profile">@desnorte</a></i>
</p>

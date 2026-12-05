# 📝 ANOTAÇÕES — Addon RPG (anotações de trabalho)

> Arquivo de anotações do assistente. Registrando decisões, referências e TODOs.

## Referência enviada (12/2025)

`referencias/file_000000002c30820ebed8ef2431b44f26.png` — estilo: RPG medieval sombrio, pixel/blocky.

### O que a referência mostra

1. **Criatura verde tipo troll/orc (esquerda)**
   - Cabeça grande (~1/3 da altura), sem orelhas visíveis
   - Olhos **amarelos brilhantes**, dentes **irregulares e salientes**
   - Pele verde-escura + manchas marrons e verde-claras (musgo)
   - Corpo musculoso, peito largo, braços grossos
   - Tanga marrom/vermelha escura, cinto
   - Segura espada serrilhada cinza

2. **Chefe orc/ogro (centro)**
   - Corcunda, braços desproporcionalmente enormes
   - Olhos **vermelhos**, presas grandes, boca larga
   - **Ombreiras com espinhos** (marrom escuro + cinza)
   - **Tanga vermelha** com detalhes
   - Clava com espinhos no ombro
   - Bem maior que orc normal → vibes de boss

3. **Dois lobos terríveis (direita)**
   - Cabeças grandes e quadradas, orelhas em pé
   - Olhos **vermelhos brilhantes**, focinho alongado, dentes brancos
   - **Espinhos nas costas, ombros e cauda**
   - Pernas musculosas, garras grandes
   - Um mais escuro (cinza + preto), outro mais claro (cinza)
   - Postura agachada agressiva

4. **Armas**
   - Machado de **duas lâminas**, aço escuro com manchas vermelhas
   - 2 espadas longas retas, aço escuro, manchas vermelhas, guardas escuras blocadas

### Paleta extraída
- Verde pele escuro: #2E5A23 / #4a7a30; claro: #8BC34A; marrom: #5D4037
- Aço escuro: #565b63 / #6b7280; manchas vermelhas: #8a1f1a; vermelho vivo: #d43a2f
- Olhos vermelhos: #ff2a1a; olhos amarelos: #ffd23f

## Decisões aplicadas (v0.2.0)

- [x] Goblin: cabeça maior, olhos amarelos brilhantes, dentes irregulares, manchas de musgo, braços musculosos
- [x] Orc: presas + mandíbula saliente (cube novo), ombreiras com espinhos (cubes), tanga vermelha, olhos vermelhos, braços grossos
- [x] Lobo: 5 espinhos novos (3 nas costas + 2 ombros), paleta mais escura, olhos vermelho-vivo, garras brancas maiores
- [x] Espada: lâmina mais longa, aço escuro, manchas vermelhas, guarda escura, pomo com gema vermelha
- [x] Machado: **duas lâminas**, aço escuro + manchas vermelhas
- [x] Adaga: aço escuro + manchas vermelhas (acento de veneno no topo)
- [x] Texturas de armas agora 64x64 (mais detalhe)
- [x] Ícones redesenhados no novo estilo
- [ ] Slime: não está na referência → mantido (melhorias menores só)

## Prints do jogo (12/05) — diagnóstico do bug "nada mudou"

Usuário mandou 3 prints (apagados após análise pra não pesar no repo):
- Hotbar com slots vazios onde estariam as armas → ícones não carregam
- Nenhum item na mão (1ª pessoa) → attachable não renderiza
- Lobo com aparência vanilla → texturas/modelos do RP não aplicam

### CAUSA RAIZ ENCONTRADA: dependência cíclica entre packs
- BP dependia do RP **e** RP dependia do BP ao mesmo tempo.
- O Bedrock valida dependências e o ciclo impede a aplicação correta dos packs
  (sintomas: exatamente o que o usuário viu — nada customizado aparece).
- **Correção (v0.3.0)**: removida a dependência do RP; só o BP declara o RP
  (assim ativar o BP ativa o RP junto). Packs agora não dependem de ativação manual.

## Redesign total (v0.3.0) — pedido: "modelos totalmente diferentes dos normais do Mine"

- [x] **Orc Colosso**: ~4,2 blocos de altura (68px), colosso com pernas curtas e largas,
  torso 26x26x18, cabeça baixa e à frente (corcunda), chifres, presas, mandíbula com dentes,
  ombreiras de metal com espinhos, cinto de ouro, saia vermelha, braços 8x30x8 com punhos
  e garras. Hitbox 2.2x4.2, 80 HP, 12 de dano, knockback resistente (0.9), reach 2.2x.
- [x] **Goblin**: esguio, corcunda, cabeça 8x8x8 com **orelhas enormes de lado** (4x5x2),
  nariz pontudo 2x2x3, olhos amarelos grandes com brilho, sorriso serrilhado, braços finos
  2x9x2, tanga esfarrapada. Hitbox 0.6x1.35.
- [x] **Slime**: **redondo** (3 cubos: base 8x3x8 + núcleo 14x8x14 + topo 8x3x8), olhos e
  boquinha, gel com centro claro e bordas escuras + bolhas. Animação idle de pulso
  (amassa/estica) + animação de **pulo** (pula e estica) quando anda. jump_strength 1.0.
- [x] **Lobo Terrível**: fera 1,9 blocos, corpo 14x12x28 + peito saliente, cabeça 12x12x12
  com mandíbula 8x4x6 e presas, espinhos 3x3x3 (3 nas costas + 2 nos ombros) com ponta
  vermelha, garras brancas, cauda erguida que abana. Hitbox 1.2x1.9, 30 HP, 8 de dano.
- [x] Ícones das armas redesenhados de novo (espada c/ gema, machado duplo, adaga c/ veneno).
- [x] Animações refeitas: orc pesado (passos largos + balanço de corpo), goblin rápido,
  lobo com trote de 4 patas + cauda, slime com pulso + pulo; idle novo pro orc e pro lobo.
- [x] Nomes: Orc → **Orc Colosso** (pt/en).

## Correções de bugs do v0.2.0 encontradas no caminho
- [x] Client entity do lobo apontava para `animation.rpg.wolf.*` mas o arquivo define
  `animation.rpg.dire_wolf.*` (e agora `orc.idle` e `slime.hop` registrados).

## v0.4.0 (feedback do print do Orc Colosso + lobo: "10 quadrados só, horrível")

- [x] **Orc Colosso refeito do zero: 56 cubos**, textura 128x128 detalhada:
  peito 20x20x14 + barriga saliente + pelve + cinto com fivela + saia esfarrapada
  (pixels transparentes na barra) + peitoral de metal com brasao de gema + 3 espinhos
  dorsais + caveira 12x12x12 com sobrancelha, nariz, mandibula com dentes, 2 presas,
  2 chifres (base+ponta), 2 orelhas; bracos com ombreira placa+topo+2 espinhos,
  braço superior, pulseira, antebraço, punho e 3 dedos; pernas com coxa, canela
  (faixas de tecido), pe e 2 dedos com garra. Altura ~66px (~4,1 blocos).
- [x] **Lobo Terrível refeito do zero: 42 cubos**, textura 128x128:
  torso 14x11x26 + peito + quadril + pescoco + 2 jubas laterais + caveira 10x9x10 +
  focinho + mandibula + nariz + 2 presas + 2 orelhas + 6 espinhos (4 dorso + 2 ombros)
  + cauda de 2 segmentos + 4 pernas (superior+inferior+pata+2 garras cada).
  Altura ~37px (~2,3 blocos), comprimento ~63px.
- [x] Goblin e Slime INTOCATOS (aprovados pelo usuario). Goblin: animacao de andar
  mais visivel (freq 55->65, pernas 42->48, bracos 38->44, bob de corpo/cabeca maior).
- [x] Bug das armas (icones invisiveis + arma invisivel): analise estatica esgotada
  sem achar desvio (comparado com bedrock-examples oficial e addon real hollow-crown).
  Acao aplicada: `minecraft:icon` mudado do formato string para o formato OBJETO
  canonico da doc Microsoft: {"textures": {"default": "rpg_sword"}}.
  **PLANO SE CONTINUAR INVISIVEL**: pedir print do Content Log GUI
  (Configuracoes -> Criador -> "Log de Conteudo GUI" ativado + entrar no mundo e
  abrir o log) - e a unica evidencia que falta para cravar a causa raiz.
- [x] Validacao automatica: 38 JSONs validos, ZERO sobreposicao de UV nos 2 atlas
  (achadas e corrigidas: fist/shPlate/skirtB do orc, mane/legUpper do lobo, espinhos
  de braco do orc dividiam UV com espinho dorsal com TAMANHOS diferentes, rugas do
  rosto apagavam a metade de cima dos olhos - olhos agora 2x2 com brilho).
- Colisoes: orc 2.2x4.0, lobo 1.3x2.0.

## Versões
- v0.1.0 — pack inicial
- v0.1.1 — fix raridade/formato dos itens + attachable com binding
- v0.2.0 — redesign baseado na referência (mobs/arma)
- v0.3.0 — **fix dependência cíclica** + redesign total dos 4 mobs + ícones + animações
- v0.4.0 — Orc (56 cubos) e Lobo (42 cubos) refeitos; goblin walk mais visível;
  ícone dos itens em formato objeto (canônico); validação de UV automática

## TODO / próximas ideias
- [ ] Boss **Rei Goblin** (do tamanho do ogro da referência, com clava) — precisa de eventos/component groups
- [ ] Mobs segurando armas (attachable por mob + equipamento no BP)
- [ ] Variante de lobo mais clara (segunda textura + componente variant)
- [ ] Sons próprios
- [ ] Confirmar em jogo: armas visíveis na mão + ícones (v0.4.0; se falhar, Content Log GUI)
- [ ] Confirmar em jogo: orc/lobo novos (v0.4.0)
- [ ] Cajado mágico (bola de fogo) via script

## Bugs corrigidos (histórico)
- v0.1.1: itens em format 1.21.0 com `minecraft:rarity` (exige 1.21.30) → item não carregava = ícone/arma invisíveis
- v0.1.1: attachable sem `binding` no bone raiz → arma não presa na mão; agora usa model binding oficial
- Rebase inicial do PR: repositório vazio, main órfã → rebase para criar histórico comum
- Uploads do usuário entram em `referencias/` (branch do PR)

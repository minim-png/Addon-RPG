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

## TODO / próximas ideias
- [ ] Boss **Rei Goblin** (do tamanho do ogro da referência, com clava) — precisa de eventos/component groups
- [ ] Mobs segurando armas (attachable por mob + equipamento no BP)
- [ ] Variante de lobo mais clara (segunda textura + componente variant)
- [ ] Sons próprios
- [ ] Cajado mágico (bola de fogo) via script

## Bugs corrigidos (histórico)
- v0.1.1: itens em format 1.21.0 com `minecraft:rarity` (exige 1.21.30) → item não carregava = ícone/arma invisíveis
- v0.1.1: attachable sem `binding` no bone raiz → arma não presa na mão; agora usa model binding oficial
- Rebase inicial do PR: repositório vazio, main órfã → rebase para criar histórico comum
- Uploads do usuário entram em `referencias/` (branch do PR)

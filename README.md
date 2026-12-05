# Addon RPG 🗡️

Addon de RPG medieval clássico para **Minecraft Bedrock Edition** (1.21+), com mobs
próprios, texturas pixel art geradas pixel a pixel e armas com **modelagem 3D na mão**.

## Instalação

1. Baixe o arquivo **`Addon-RPG.mcaddon`** [neste link direto](https://github.com/minim-png/Addon-RPG/raw/refs/heads/vibe/addon-rpg-starter-260beb/Addon-RPG.mcaddon) (ou na raiz do repositório).
2. **Remova as versões antigas** do addon (Configurações → Recursos/Armazenamento) antes de importar.
3. Abra o arquivo — o Minecraft importa os dois packs automaticamente.
4. Ao criar/editar o mundo, ative:
   - **Addon RPG [Comportamento]** em *Pacotes de Comportamento*
   - **Addon RPG [Recursos]** em *Pacotes de Recursos*
5. Se algo não carregar, ative **Experimentos** nas configurações do mundo.

## Conteúdo (v0.5.0)

### Mobs (modelos 100% próprios, nada de modelo vanilla)

| Mob | Altura | Vida | Dano | Onde aparece | Drops |
|---|---|---|---|---|---|
| **Goblin** | 1,3 blocos | 16 | 3 | Superfície, à noite | Esmeralda, pepita de ferro, 10% Adaga |
| **Orc Colosso** | **4,2 blocos (56 cubos)** | 80 | 12 | Superfície, à noite | Ferro, ouro, ~8% Machado |
| **Slime da Floresta** | 0,9 blocos (redondo, pula) | 16 | 3 | Subterrâneo (Y ≤ 40) | Bola de slime |
| **Lobo Terrível** | 2,3 blocos (52 cubos) | 30 | 8 | Superfície, à noite | Ossos, couro |

- **Orc Colosso**: bruto gigante totalmente remodelado (56 cubos, textura 128x128) com
  peitoral de metal com brasão de gema, ombreiras com espinhos, chifres, presas, cinto de
  ouro, saia esfarrapada, dedos e garras separados, olhos vermelhos brilhantes.
- **Goblin**: esguio e corcunda, com orelhas enormes, nariz pontudo, olhos amarelos
  brilhantes e sorriso serrilhado.
- **Slime da Floresta**: bolinha de gelatina redonda que pula e amassa/estica ao andar.
- **Lobo Terrível**: fera totalmente remodelada (52 cubos, textura 128x128), corpo
  comprido com crina, juba no peito, pelagem na barriga, tufos no quadril e cotovelos,
  6 espinhos com ponta vermelha, mandíbula com presas, garras separadas e cauda de dois
  segmentos.

Todos geram naturalmente no Overworld (e têm ovo de spawn no criativo).

### Armas (com modelo 3D na mão + ícone pixel art próprio)

| Arma | Dano | Durabilidade | Receita | Extra |
|---|---|---|---|---|
| **Espada de Aço** | +8 | 1300 | 2 ferro + 1 graveto | Raridade incomum |
| **Machado de Batalha** | +10 | 1100 | 2 ferro + graveto (formato de machado) | Corta madeira rápido |
| **Adaga Sombria** | +5 | 700 | 1 ferro + 1 graveto | **25% de chance de envenenar** o alvo (magia via script) |

Todas encantáveis e reparáveis com barras de ferro na bigorna. Na v0.5.0 os
attachables usam render controller próprio (`controller.render.rpg_item`) e o
`item_texture.json` fica em `textures/` — modelo 3D na mão e ícones funcionando.

## Estrutura

```
Addon_RPG_BP/   # Behavior Pack: entidades, IA, spawns, drops, receitas, itens, script
Addon_RPG_RP/   # Resource Pack: modelos 3D, texturas pixel art, animações, attachables
tools/          # Gerador de assets (texturas + geometrias) em Python
Addon-RPG.mcaddon  # Pacote pronto para importar
```

## Regenerar assets

As texturas e geometrias são geradas por código (pixel art programática):

```bash
pip install pillow
python3 tools/build_assets.py
```

Isso recria todas as texturas (`Addon_RPG_RP/textures/`), as geometrias
(`Addon_RPG_RP/models/`) e o `Addon-RPG.mcaddon`.

## Ajustes rápidos

- **Orientação da arma na mão:** edite as rotações em
  `Addon_RPG_RP/animations/weapons.animation.json`
  (`first_person` / `third_person`).
- **Chance/duração do veneno da adaga:** constantes no topo de
  `Addon_RPG_BP/scripts/main.js`.
- **Stats dos mobs:** `Addon_RPG_BP/entities/*.json`.

## Roadmap

- [ ] Cajados mágicos (bola de fogo, cura) via script API
- [ ] Sistema de nível/XP com scoreboards
- [ ] Mini-boss: Rei Goblin
- [ ] Sons próprios para os mobs
- [ ] Armaduras RPG

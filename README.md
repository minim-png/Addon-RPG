# Addon RPG 🗡️

Addon de RPG medieval clássico para **Minecraft Bedrock Edition** (1.21+), com mobs
próprios, texturas pixel art geradas pixel a pixel e armas com **modelagem 3D na mão**.

## Instalação

1. Baixe o arquivo **`Addon-RPG.mcaddon`** (ou clone o repositório e compacte as pastas).
2. Abra o arquivo — o Minecraft importa os dois packs automaticamente.
3. Ao criar/editar o mundo, ative:
   - **Addon RPG [Comportamento]** em *Pacotes de Comportamento*
   - **Addon RPG [Recursos]** em *Pacotes de Recursos*
4. Se algo não carregar, ative **Experimentos** nas configurações do mundo.

## Conteúdo (v0.1.0)

### Mobs

| Mob | Vida | Dano | Onde aparece | Drops |
|---|---|---|---|---|
| **Goblin** | 16 | 3 | Superfície, à noite | Esmeralda, pepita de ferro, 10% Adaga |
| **Orc** | 40 | 7 | Superfície, à noite | Ferro, ouro, ~8% Machado |
| **Slime da Floresta** | 12 | 2 | Subterrâneo (Y ≤ 40) | Bola de slime |
| **Lobo Terrível** | 24 | 6 | Superfície, à noite | Ossos, couro |

Todos geram naturalmente no Overworld (e têm ovo de spawn no criativo).

### Armas (com modelo 3D na mão + ícone pixel art próprio)

| Arma | Dano | Durabilidade | Receita | Extra |
|---|---|---|---|---|
| **Espada de Aço** | +8 | 1300 | 2 ferro + 1 graveto | Raridade incomum |
| **Machado de Batalha** | +10 | 1100 | 2 ferro + graveto (formato de machado) | Corta madeira rápido |
| **Adaga Sombria** | +5 | 700 | 1 ferro + 1 graveto | **25% de chance de envenenar** o alvo (magia via script) |

Todas encantáveis e reparáveis com barras de ferro na bigorna.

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

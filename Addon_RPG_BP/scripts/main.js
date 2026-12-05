import { world, EquipmentSlot } from "@minecraft/server";

const POISON_CHANCE = 0.25;
const POISON_TICKS = 80;

world.afterEvents.entityHitEntity.subscribe((event) => {
  const attacker = event.damagingEntity;
  const target = event.hitEntity;
  if (!attacker || attacker.typeId !== "minecraft:player") return;
  if (!target) return;

  const equippable = attacker.getComponent("minecraft:equippable");
  const held = equippable?.getEquipment(EquipmentSlot.Mainhand);
  if (held?.typeId !== "rpg:dagger") return;
  if (Math.random() > POISON_CHANCE) return;

  try {
    target.addEffect("poison", POISON_TICKS, { amplifier: 1 });
    attacker.dimension.spawnParticle(
      "minecraft:critical_hit_emitter",
      target.location
    );
  } catch (e) {
    console.warn(`[Addon RPG] erro ao aplicar veneno: ${e}`);
  }
});

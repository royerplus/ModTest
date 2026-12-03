/**
 * Live `@minecraft/server@2.11.0` runtime adapter factory (ZERO experimental toggles,
 * ZERO `@minecraft/server-graphics` imports).
 *
 * Imported ONLY by `src/main.ts` when bundled into `packs/behavior_pack/scripts/main.js`.
 */

import {
  BlockPermutation,
  BlockVolume,
  CatmullRomSpline,
  MolangVariableMap,
  TextPrimitive,
  system,
  world,
} from '@minecraft/server';
import type { Vec3 } from '@spd/shared';
import type {
  BedrockFactories,
  BedrockRuntime,
  BedrockSystemLike,
  BedrockWorldLike,
  BlockStateMap,
} from './bedrock-types.ts';

export function createLiveBedrockRuntime(): BedrockRuntime {
  const factories: BedrockFactories = {
    createBlockVolume(from: Vec3, to: Vec3) {
      return new BlockVolume(from, to);
    },
    resolvePermutation(blockId: string, states?: BlockStateMap) {
      return states ? BlockPermutation.resolve(blockId, states) : BlockPermutation.resolve(blockId);
    },
    createMolangVariableMap() {
      return new MolangVariableMap();
    },
    createTextPrimitive(location: Vec3, text: string) {
      return new TextPrimitive(location, text) as unknown as ReturnType<
        BedrockFactories['createTextPrimitive']
      >;
    },
    createCatmullRomSpline(controlPoints?: Vec3[]) {
      const spline = new CatmullRomSpline();
      if (controlPoints) {
        spline.controlPoints = controlPoints.map((p) => ({ x: p.x, y: p.y, z: p.z }));
      }
      return spline;
    },
  };

  return {
    world: world as unknown as BedrockWorldLike,
    system: system as unknown as BedrockSystemLike,
    factories,
  };
}

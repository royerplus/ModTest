/**
 * Public entrypoint for `@spd/shared`.
 * Pure TypeScript contracts, canonical IDs, spatial math, HUD protocol, and i18n.
 * ZERO `@minecraft/*` imports.
 */

export * from './contracts.ts';
export * from './ids.ts';
export * from './spatial.ts';
export * from './hud-protocol.ts';
export * from './i18n.ts';
export {
  LOCALE_BUNDLES,
  LOCALE_NATIVE_NAMES,
  LOCALE_STATS,
  type LocaleBundleStats,
} from './generated/locales.ts';

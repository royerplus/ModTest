import { afterEach, describe, expect, test } from 'bun:test';
import {
  AVAILABLE_LOCALES,
  DEFAULT_LOCALE,
  HERO_CLASS_IDS,
  LOCALE_BUNDLES,
  LOCALE_STATS,
  capitalize,
  createI18n,
  formatPrintf,
  getAvailableLocales,
  getLocale,
  getLocaleDisplayName,
  hasTranslationKey,
  setLocale,
  stripEmphasis,
  t,
  titleCase,
  type LocaleCode,
} from '../src/index.ts';

afterEach(() => {
  setLocale(DEFAULT_LOCALE);
});

describe('i18n bundles, hot-swapping & formatting', () => {
  test('defaults to Spanish (es) and exposes all 4 locales with native names', () => {
    expect(DEFAULT_LOCALE).toBe('es');
    expect(getLocale()).toBe('es');
    expect(getAvailableLocales()).toEqual(['es', 'en', 'pt', 'fr']);
    expect(AVAILABLE_LOCALES).toEqual(['es', 'en', 'pt', 'fr']);
    expect(getLocaleDisplayName('es')).toBe('Español');
    expect(getLocaleDisplayName('en')).toBe('English');
    expect(getLocaleDisplayName('pt')).toBe('Português');
    expect(getLocaleDisplayName('fr')).toBe('Français');
  });

  test('compiles all 4,996 real upstream keys plus custom mod.* keys with 100% locale parity', () => {
    const enKeys = Object.keys(LOCALE_BUNDLES.en);
    for (const loc of AVAILABLE_LOCALES) {
      expect(LOCALE_STATS[loc].upstream).toBe(4996);
      expect(LOCALE_STATS[loc].custom).toBeGreaterThanOrEqual(80);
      expect(LOCALE_STATS[loc].total).toBe(
        LOCALE_STATS[loc].upstream + LOCALE_STATS[loc].custom,
      );
      expect(Object.keys(LOCALE_BUNDLES[loc]).length).toBe(enKeys.length);
    }

    // Leading space after '=' in upstream _es files was stripped per Java .properties spec
    const gnollSapperEs = t('actors.mobs.gnollsapper.name', undefined, 'es');
    expect(gnollSapperEs.startsWith(' ')).toBe(false);
    expect(gnollSapperEs.length).toBeGreaterThan(0);

    // Intentionally empty upstream keys exist and return '' rather than raw key
    expect(hasTranslationKey('actors.buffs.buff.heromsg', 'en')).toBe(true);
    expect(t('actors.buffs.buff.heromsg', undefined, 'en')).toBe('');
  });

  test('resolves authoritative upstream SPD keys across all 4 locales and all 6 hero classes', () => {
    expect(t('scenes.titlescene.enter', undefined, 'en')).toBe('Enter the Dungeon');
    expect(t('scenes.titlescene.enter', undefined, 'es')).toBe('Entrar a la Mazmorra');
    expect(t('scenes.heroselectscene.title', undefined, 'en')).toBe('Choose Your Hero');
    expect(t('levels.features.chasm.chasm', undefined, 'es')).toBe('Abismo');
    expect(t('levels.features.chasm.chasm', undefined, 'en')).toBe('Chasm');
    expect(t('actors.mobs.goo.name', undefined, 'en').toLowerCase()).toContain('goo');
    expect(t('actors.mobs.npcs.ghost.name', undefined, 'en').toLowerCase()).toContain('ghost');
    expect(t('actors.mobs.npcs.ratking.name', undefined, 'en').toLowerCase()).toContain('rat king');
    // Upstream typo key preserved
    expect(hasTranslationKey('levels.level.entrace_name', 'en')).toBe(true);

    for (const cls of HERO_CLASS_IDS) {
      for (const loc of AVAILABLE_LOCALES) {
        expect(t(`actors.hero.heroclass.${cls}`, undefined, loc)).not.toBe(
          `actors.hero.heroclass.${cls}`,
        );
        expect(t(`mod.hero_select.${cls}.name`, undefined, loc)).not.toBe(
          `mod.hero_select.${cls}.name`,
        );
        expect(t(`mod.hero_select.${cls}.desc`, undefined, loc)).not.toBe(
          `mod.hero_select.${cls}.desc`,
        );
        expect(t(`mod.hero_select.${cls}.gear`, undefined, loc)).not.toBe(
          `mod.hero_select.${cls}.gear`,
        );
      }
    }
  });

  test('includes comprehensive custom mod.* UI, language, chasm, controls, and credits keys', () => {
    const requiredModKeys = [
      'mod.title.enter',
      'mod.title.language',
      'mod.title.settings',
      'mod.title.journal',
      'mod.title.rankings',
      'mod.title.badges',
      'mod.title.about',
      'mod.title.click_hint',
      'mod.lang.title',
      'mod.lang.current',
      'mod.hero_select.title',
      'mod.hero_select.start',
      'mod.chasm.title',
      'mod.chasm.confirm',
      'mod.chasm.cancel',
      'mod.controls.move_8dir',
      'mod.controls.double_click_enemy',
      'mod.controls.right_click_inspect',
      'mod.controls.shift_wait',
      'mod.controls.space_search',
      'mod.controls.quickslots',
      'mod.about.derivative_notice',
      'mod.about.freesound_credit',
    ];

    for (const key of requiredModKeys) {
      for (const loc of AVAILABLE_LOCALES) {
        const value = t(key, undefined, loc);
        expect(value).not.toBe(key);
        expect(value.length).toBeGreaterThan(0);
      }
    }
  });

  test('supports live hot-swapping, case-insensitive lookup, fallback, and isolated instances', () => {
    expect(t('scenes.titlescene.enter')).toBe('Entrar a la Mazmorra');
    expect(t('SCENES.TITLESCENE.ENTER')).toBe('Entrar a la Mazmorra');

    setLocale('en');
    expect(getLocale()).toBe('en');
    expect(t('scenes.titlescene.enter')).toBe('Enter the Dungeon');

    setLocale('fr');
    expect(t('mod.title.language')).toBe('Langue');

    // Missing key returns exact caller key
    expect(t('nonexistent.key.xyz')).toBe('nonexistent.key.xyz');

    // Invalid locale throws RangeError on setLocale
    expect(() => setLocale('xx' as LocaleCode)).toThrow(RangeError);

    // Isolated instance does not mutate global active locale
    const iso = createI18n('pt');
    expect(iso.getLocale()).toBe('pt');
    expect(getLocale()).toBe('fr');
    expect(iso.t('mod.title.enter')).toBe('Entrar na Masmorra');
    iso.setLocale('en');
    expect(iso.t('mod.title.enter')).toBe('Enter the Dungeon');
    expect(getLocale()).toBe('fr');
  });

  test('no-arg passthrough preserves literal single % in real upstream strings', () => {
    const blazingDesc = t('actors.buffs.championenemy$blazing.desc', undefined, 'en');
    expect(blazingDesc).toContain('%');
    expect(t('actors.buffs.championenemy$blazing.desc', [], 'en')).toBe(blazingDesc);
    expect(t('actors.buffs.championenemy$blazing.desc', {}, 'en')).toBe(blazingDesc);
  });

  test('formats Java printf sequential, positional, thousands, float, and %% specifiers', () => {
    expect(formatPrintf('You hit %s for %d damage (100%%).', ['rat', 7], 'en')).toBe(
      'You hit rat for 7 damage (100%).',
    );
    expect(formatPrintf('%2$s dealt %1$d dmg to %2$s!', [12, 'Goo'], 'en')).toBe(
      'Goo dealt 12 dmg to Goo!',
    );
    expect(formatPrintf('Gold: %,d', [1234567], 'en')).toBe('Gold: 1,234,567');
    expect(formatPrintf('Oro: %,d', [1234567], 'es')).toBe('Oro: 1.234.567');
    expect(formatPrintf('Or: %,d', [1234567], 'fr')).toBe('Or: 1 234 567');
    expect(formatPrintf('Rate: %.2f / %1$.0f', [3.14159], 'en')).toBe('Rate: 3.14 / 3');
    expect(formatPrintf('Loud: %S', ['goo'], 'en')).toBe('Loud: GOO');
    // Missing args do not throw
    expect(formatPrintf('Keep %s and %2$d', ['ok'], 'en')).toBe('Keep ok and %2$d');
  });

  test('supports {name} named interpolation safely and Record params for printf keys', () => {
    expect(t('mod.lang.current', { lang: 'Español' }, 'es')).toBe('Idioma actual: Español');
    expect(t('mod.lang.current', { lang: 'English' }, 'en')).toBe('Current language: English');
    // Substituted value containing %s must NOT be re-interpolated by printf
    expect(t('mod.lang.current', { lang: '100%solid' }, 'en')).toBe('Current language: 100%solid');

    // Upstream printf key called with Record params (as in DomainEvent log)
    expect(t('actors.char.defeat', { name: 'rat' }, 'en')).toBe('you defeated rat.');
    expect(t('actors.char.defeat', { name: 'rata' }, 'es')).toBe('has vencido a rata.');
    // Upstream offscreen death key takes no placeholders
    expect(t('actors.mobs.mob.died', undefined, 'en')).toBe(
      'You hear something die in the distance.',
    );
  });

  test('capitalize, titleCase, and stripEmphasis match Messages.java behavior', () => {
    expect(capitalize('warrior', 'en')).toBe('Warrior');
    expect(capitalize('', 'en')).toBe('');
    expect(titleCase('potion of healing', 'en')).toBe('Potion of Healing');
    expect(titleCase('the wand of magic missile', 'en')).toBe('The Wand of Magic Missile');
    expect(titleCase('poción de curación', 'es')).toBe('Poción de curación');
    expect(titleCase('potion de soin', 'fr')).toBe('Potion de soin');
    expect(stripEmphasis('Developed by: _Evan Debenham_ and _Watabou_')).toBe(
      'Developed by: Evan Debenham and Watabou',
    );
  });

  test('hardens getLocaleDisplayName, formatPrintf float/numeric edge cases, and stripEmphasis double underscores', () => {
    // getLocaleDisplayName prototype safety
    for (const key of ['toString', 'constructor', '__proto__', 'hasOwnProperty', 'de']) {
      const display = getLocaleDisplayName(key as LocaleCode);
      expect(typeof display).toBe('string');
      expect(display).toBe(key);
    }

    // Float precision > 100 clamps safely to 100 without throwing RangeError
    expect(() => formatPrintf('%.101f', [1.5], 'en')).not.toThrow();
    expect(formatPrintf('%.101f', [1.5], 'en')).toBe(`1.5${'0'.repeat(99)}`);
    expect(() => formatPrintf('%.999999f', [2.25], 'en')).not.toThrow();
    expect(formatPrintf('%.999999f', [2.25], 'en')).toBe(`2.25${'0'.repeat(98)}`);

    // Negative zero normalized after rounding
    expect(formatPrintf('%.0f', [-0.4], 'en')).toBe('0');
    expect(formatPrintf('%.2f', [-0.001], 'en')).toBe('0.00');
    expect(formatPrintf('%,.2f', [-0.001], 'es')).toBe('0,00');
    expect(formatPrintf('%.2f', [-0.01], 'en')).toBe('-0.01');

    // Grouped floats avoid double-dot collision in es/pt while non-grouped %.Nf keeps '.'
    expect(formatPrintf('%,.2f', [1234567.89], 'es')).toBe('1.234.567,89');
    expect(formatPrintf('%,.2f', [1234567.89], 'pt')).toBe('1.234.567,89');
    expect(formatPrintf('%,.2f', [1234567.89], 'fr')).toBe('1 234 567,89');
    expect(formatPrintf('%,.2f', [1234567.89], 'en')).toBe('1,234,567.89');
    expect(formatPrintf('%,.2f', [-1234567.89], 'es')).toBe('-1.234.567,89');
    expect(formatPrintf('%.2f', [3.14159], 'es')).toBe('3.14');

    // Empty and whitespace-only strings are NOT coerced to 0 for numeric specifiers
    expect(formatPrintf('%d', [''], 'en')).toBe('');
    expect(formatPrintf('%d', ['   '], 'en')).toBe('   ');
    expect(formatPrintf('%,d', [''], 'es')).toBe('');
    expect(formatPrintf('%.2f', [''], 'en')).toBe('');
    expect(formatPrintf('%.2f', [' \t '], 'en')).toBe(' \t ');
    expect(formatPrintf('%d', ['42'], 'en')).toBe('42');
    expect(formatPrintf('%.2f', [' 3.5 '], 'en')).toBe('3.50');

    // stripEmphasis strips __...__ double-underscore wrappers while preserving existing cases
    const frAggressiveBarrier = t('actors.hero.talent.aggressive_barrier.meta_desc', undefined, 'fr');
    const strippedFr = stripEmphasis(frAggressiveBarrier);
    expect(strippedFr.startsWith('Si ce talent est acquis par un autre héros')).toBe(true);
    expect(strippedFr).not.toContain('_');
    expect(stripEmphasis('_one_ and _two_')).toBe('one and two');
    expect(stripEmphasis('_a__b_')).toBe('ab');
    expect(stripEmphasis('_lonely')).toBe('_lonely');
    expect(stripEmphasis('lonely_')).toBe('lonely_');
  });
});

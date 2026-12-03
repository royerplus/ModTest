/**
 * Multi-language runtime localization resolver for Shattered Pixel Dungeon Bedrock Edition.
 *
 * Defaults to Spanish (`'es'`) per user request, supports hot-swapping across
 * `'es' | 'en' | 'pt' | 'fr'`, falls back `requestedLocale -> 'en' -> key`,
 * and faithfully mirrors upstream `Messages.java` semantics (lowercase lookup,
 * no-arg passthrough preserving literal single `%`, Java `printf` sequential &
 * positional formatting, `{name}` named interpolation, `capitalize`, and `titleCase`).
 */

import type { LocaleCode } from './contracts.ts';
import { LOCALE_BUNDLES, LOCALE_NATIVE_NAMES, LOCALE_STATS } from './generated/locales.ts';

export const DEFAULT_LOCALE: LocaleCode = 'es';

export const AVAILABLE_LOCALES: readonly LocaleCode[] = ['es', 'en', 'pt', 'fr'] as const;

export type I18nParams =
  | ReadonlyArray<string | number>
  | Readonly<Record<string, string | number>>;

export interface I18nInstance {
  getLocale(): LocaleCode;
  setLocale(locale: LocaleCode): LocaleCode;
  hasKey(key: string, locale?: LocaleCode): boolean;
  t(key: string, paramsOrArgs?: I18nParams, locale?: LocaleCode): string;
  capitalize(str: string, locale?: LocaleCode): string;
  titleCase(str: string, locale?: LocaleCode): string;
}

const ENGLISH_TITLE_NO_CAPS = new Set<string>([
  'a',
  'an',
  'and',
  'of',
  'by',
  'to',
  'the',
  'x',
  'for',
]);

let activeLocale: LocaleCode = DEFAULT_LOCALE;

export function isLocaleCode(value: string): value is LocaleCode {
  return value === 'es' || value === 'en' || value === 'pt' || value === 'fr';
}

export function getAvailableLocales(): readonly LocaleCode[] {
  return AVAILABLE_LOCALES;
}

export function getLocaleDisplayName(locale: LocaleCode): string {
  return isLocaleCode(locale) ? LOCALE_NATIVE_NAMES[locale] : String(locale);
}

export function getLocaleStats(): typeof LOCALE_STATS {
  return LOCALE_STATS;
}

export function getLocale(): LocaleCode {
  return activeLocale;
}

export function setLocale(locale: LocaleCode): LocaleCode {
  if (!isLocaleCode(locale)) {
    throw new RangeError(`Unsupported locale: ${String(locale)}`);
  }
  activeLocale = locale;
  return activeLocale;
}

function formatThousands(intValue: number, locale: LocaleCode): string {
  const negative = intValue < 0;
  const digits = Math.abs(Math.trunc(intValue)).toString();
  if (digits.includes('e') || digits.includes('E')) {
    return negative ? `-${digits}` : digits;
  }
  const sep = locale === 'en' ? ',' : locale === 'fr' ? ' ' : '.';
  const grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, sep);
  return negative ? `-${grouped}` : grouped;
}

function formatFloat(
  numValue: number,
  precision: number | undefined,
  grouping: boolean,
  locale: LocaleCode,
): string {
  const rawPrecision = precision ?? 6;
  const clampedPrecision = Number.isFinite(rawPrecision)
    ? Math.max(0, Math.min(100, Math.trunc(rawPrecision)))
    : rawPrecision > 0
      ? 100
      : 0;
  const fixedRaw = numValue.toFixed(clampedPrecision);
  const fixed = /^-0(?:\.0+)?$/.test(fixedRaw) ? fixedRaw.slice(1) : fixedRaw;
  if (!grouping) {
    return fixed;
  }
  if (fixed.includes('e') || fixed.includes('E')) {
    return fixed;
  }
  const [intPart = '0', fracPart] = fixed.split('.');
  const negative = intPart.startsWith('-');
  const absDigits = negative ? intPart.slice(1) : intPart;
  const groupSep = locale === 'en' ? ',' : locale === 'fr' ? ' ' : '.';
  const decSep = locale === 'en' ? '.' : ',';
  const grouped = absDigits.replace(/\B(?=(\d{3})+(?!\d))/g, groupSep);
  const signed = negative ? `-${grouped}` : grouped;
  return fracPart !== undefined ? `${signed}${decSep}${fracPart}` : signed;
}

const PRINTF_SPECIFIER_RE = /%(?:%|(?:(\d+)\$)?(,)?(?:\.(\d+))?([sdfSDF]))/g;

/**
 * Formats Java `String.format` sequential and positional specifiers (`%s`, `%d`, `%,d`,
 * `%.Nf`, `%N$s`, `%N$d`, `%N$,d`, `%N$.Nf`, `%%`) safely without throwing on mismatches.
 */
export function formatPrintf(
  template: string,
  args: ReadonlyArray<string | number>,
  locale: LocaleCode = DEFAULT_LOCALE,
): string {
  let seqIndex = 0;

  return template.replace(
    PRINTF_SPECIFIER_RE,
    (
      match: string,
      posStr: string | undefined,
      commaFlag: string | undefined,
      precStr: string | undefined,
      spec: string | undefined,
    ): string => {
      if (match === '%%') {
        return '%';
      }
      if (spec === undefined) {
        return match;
      }

      const argIndex = posStr !== undefined ? Number.parseInt(posStr, 10) - 1 : seqIndex++;
      if (argIndex < 0 || argIndex >= args.length) {
        return match;
      }
      const rawArg = args[argIndex];
      if (rawArg === undefined) {
        return match;
      }

      const lowerSpec = spec.toLowerCase();
      if (lowerSpec === 's') {
        const text = String(rawArg);
        return spec === 'S' ? text.toUpperCase() : text;
      }

      if (typeof rawArg === 'string' && rawArg.trim() === '') {
        return rawArg;
      }
      const numVal = typeof rawArg === 'number' ? rawArg : Number(rawArg);
      if (!Number.isFinite(numVal)) {
        return String(rawArg);
      }

      if (lowerSpec === 'd') {
        const truncated = Math.trunc(numVal);
        return commaFlag ? formatThousands(truncated, locale) : String(truncated);
      }

      if (lowerSpec === 'f') {
        const precision = precStr !== undefined ? Number.parseInt(precStr, 10) : undefined;
        return formatFloat(numVal, precision, Boolean(commaFlag), locale);
      }

      return match;
    },
  );
}

function resolveRawTemplate(key: string, requestedLocale: LocaleCode): string | undefined {
  const normKey = key.toLowerCase();
  const primaryBundle = LOCALE_BUNDLES[requestedLocale];
  if (primaryBundle && Object.prototype.hasOwnProperty.call(primaryBundle, normKey)) {
    return primaryBundle[normKey];
  }
  const enBundle = LOCALE_BUNDLES.en;
  if (enBundle && Object.prototype.hasOwnProperty.call(enBundle, normKey)) {
    return enBundle[normKey];
  }
  return undefined;
}

export function hasTranslationKey(key: string, locale: LocaleCode = activeLocale): boolean {
  const effectiveLocale = isLocaleCode(locale) ? locale : 'en';
  return resolveRawTemplate(key, effectiveLocale) !== undefined;
}

function interpolateTemplate(
  template: string,
  paramsOrArgs: I18nParams | undefined,
  locale: LocaleCode,
): string {
  if (paramsOrArgs === undefined) {
    // Matches Messages.java: preserves literal single `%` while unescaping Java printf `%%` -> `%`
    return template.includes('%%') ? template.replace(/%%/g, '%') : template;
  }

  if (Array.isArray(paramsOrArgs)) {
    if (paramsOrArgs.length === 0) {
      return template.includes('%%') ? template.replace(/%%/g, '%') : template;
    }
    return formatPrintf(template, paramsOrArgs, locale);
  }

  const record = paramsOrArgs as Readonly<Record<string, string | number>>;
  const keys = Object.keys(record);
  if (keys.length === 0) {
    return template.includes('%%') ? template.replace(/%%/g, '%') : template;
  }

  let usedNamed = false;
  let result = template.replace(/\{([A-Za-z0-9_.-]+)\}/g, (match, name: string) => {
    if (Object.prototype.hasOwnProperty.call(record, name)) {
      const val = record[name];
      if (val !== undefined) {
        usedNamed = true;
        return String(val);
      }
    }
    return match;
  });

  if (!usedNamed && template.includes('%')) {
    const orderedArgs = keys.map((k) => record[k]!);
    result = formatPrintf(result, orderedArgs, locale);
  }

  return result;
}

/**
 * Translates `key` in `locale` (defaulting to active locale), falling back to `'en'`
 * and finally returning `key` verbatim if missing.
 */
export function t(
  key: string,
  paramsOrArgs?: I18nParams,
  locale: LocaleCode = activeLocale,
): string {
  const effectiveLocale: LocaleCode = isLocaleCode(locale) ? locale : 'en';
  const raw = resolveRawTemplate(key, effectiveLocale);
  if (raw === undefined) {
    return key;
  }
  return interpolateTemplate(raw, paramsOrArgs, effectiveLocale);
}

/** Mirrors upstream `Messages.capitalize(String str)`. */
export function capitalize(str: string, locale: LocaleCode = activeLocale): string {
  if (str.length === 0) {
    return str;
  }
  const effectiveLocale = isLocaleCode(locale) ? locale : DEFAULT_LOCALE;
  return str.slice(0, 1).toLocaleUpperCase(effectiveLocale) + str.slice(1);
}

/**
 * Mirrors upstream `Messages.titleCase(String str)`:
 * - For `'en'`, capitalizes every word except prepositions (`a, an, and, of, by, to, the, x, for`),
 *   always capitalizing the very first character.
 * - For non-English locales (`es`, `pt`, `fr`), uses sentence case (`capitalize`).
 */
export function titleCase(str: string, locale: LocaleCode = activeLocale): string {
  if (str.length === 0) {
    return str;
  }
  const effectiveLocale = isLocaleCode(locale) ? locale : DEFAULT_LOCALE;
  if (effectiveLocale === 'en') {
    const parts = str.split(/(?<=\s)/);
    let out = '';
    for (const word of parts) {
      const bare = word.trim().toLowerCase().replace(/[:0-9]/g, '');
      if (ENGLISH_TITLE_NO_CAPS.has(bare)) {
        out += word;
      } else {
        out += capitalize(word, 'en');
      }
    }
    return capitalize(out, 'en');
  }
  return capitalize(str, effectiveLocale);
}

/** Strips upstream SPD `_emphasis_` (and double-underscore `__emphasis__`) markers while keeping enclosed text intact. */
export function stripEmphasis(str: string): string {
  return str.replace(/__([^_]+)__/g, '$1').replace(/_([^_]+)_/g, '$1');
}

/** Creates an isolated, hot-swappable localization instance with independent locale state. */
export function createI18n(initialLocale: LocaleCode = DEFAULT_LOCALE): I18nInstance {
  if (!isLocaleCode(initialLocale)) {
    throw new RangeError(`Unsupported locale: ${String(initialLocale)}`);
  }
  let current: LocaleCode = initialLocale;
  return {
    getLocale(): LocaleCode {
      return current;
    },
    setLocale(locale: LocaleCode): LocaleCode {
      if (!isLocaleCode(locale)) {
        throw new RangeError(`Unsupported locale: ${String(locale)}`);
      }
      current = locale;
      return current;
    },
    hasKey(key: string, locale?: LocaleCode): boolean {
      return hasTranslationKey(key, locale ?? current);
    },
    t(key: string, paramsOrArgs?: I18nParams, locale?: LocaleCode): string {
      return t(key, paramsOrArgs, locale ?? current);
    },
    capitalize(str: string, locale?: LocaleCode): string {
      return capitalize(str, locale ?? current);
    },
    titleCase(str: string, locale?: LocaleCode): string {
      return titleCase(str, locale ?? current);
    },
  };
}

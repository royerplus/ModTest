/**
 * Minimal Bun `expect()` + `describe/test/beforeEach/afterEach` adapter over `node:test`
 * for running the repository's unit tests natively in Node 24 without Bun installed.
 */
import assert from 'node:assert/strict';
import { after, afterEach, before, beforeEach, describe, it, mock } from 'node:test';

export { after as afterAll, afterEach, before as beforeAll, beforeEach, describe, it, it as test, mock };

function isDeepMatch(actual, expected) {
  if (Object.is(actual, expected)) return true;
  if (expected === null || actual === null || typeof expected !== 'object' || typeof actual !== 'object') {
    return false;
  }
  if (Array.isArray(expected)) {
    if (!Array.isArray(actual) || actual.length !== expected.length) return false;
    return expected.every((v, i) => isDeepMatch(actual[i], v));
  }
  for (const key of Object.keys(expected)) {
    if (!(key in actual) || !isDeepMatch(actual[key], expected[key])) {
      return false;
    }
  }
  return true;
}

function makeMatchers(actual, negated = false) {
  const check = (pass, msg) => {
    if (negated ? pass : !pass) {
      throw new assert.AssertionError({ message: msg, actual, expected: negated ? 'not matching' : 'matching' });
    }
  };

  const matchers = {
    get not() {
      return makeMatchers(actual, !negated);
    },
    toBe(expected) {
      check(Object.is(actual, expected), `Expected ${JSON.stringify(actual)} ${negated ? 'not ' : ''}to be ${JSON.stringify(expected)}`);
    },
    toEqual(expected) {
      let ok = false;
      try {
        assert.deepStrictEqual(actual, expected);
        ok = true;
      } catch {
        ok = false;
      }
      check(ok, `Expected deep equality${negated ? ' to fail' : ''}`);
    },
    toMatchObject(expected) {
      check(isDeepMatch(actual, expected), `Expected object ${negated ? 'not ' : ''}to match ${JSON.stringify(expected)}`);
    },
    toBeNull() {
      check(actual === null, `Expected ${String(actual)} ${negated ? 'not ' : ''}to be null`);
    },
    toBeUndefined() {
      check(actual === undefined, `Expected ${String(actual)} ${negated ? 'not ' : ''}to be undefined`);
    },
    toBeDefined() {
      check(actual !== undefined, `Expected value ${negated ? 'not ' : ''}to be defined`);
    },
    toBeTruthy() {
      check(Boolean(actual), `Expected ${String(actual)} ${negated ? 'not ' : ''}to be truthy`);
    },
    toBeFalsy() {
      check(!actual, `Expected ${String(actual)} ${negated ? 'not ' : ''}to be falsy`);
    },
    toBeGreaterThan(n) {
      check(typeof actual === 'number' && actual > n, `Expected ${actual} ${negated ? 'not ' : ''}> ${n}`);
    },
    toBeGreaterThanOrEqual(n) {
      check(typeof actual === 'number' && actual >= n, `Expected ${actual} ${negated ? 'not ' : ''}>= ${n}`);
    },
    toBeLessThan(n) {
      check(typeof actual === 'number' && actual < n, `Expected ${actual} ${negated ? 'not ' : ''}< ${n}`);
    },
    toBeLessThanOrEqual(n) {
      check(typeof actual === 'number' && actual <= n, `Expected ${actual} ${negated ? 'not ' : ''}<= ${n}`);
    },
    toBeCloseTo(expected, digits = 2) {
      const tol = Math.pow(10, -digits) / 2;
      check(typeof actual === 'number' && Math.abs(actual - expected) < tol, `Expected ${actual} close to ${expected}`);
    },
    toContain(item) {
      const ok = typeof actual === 'string' ? actual.includes(item) : Array.isArray(actual) ? actual.includes(item) : false;
      check(ok, `Expected ${JSON.stringify(actual)} ${negated ? 'not ' : ''}to contain ${JSON.stringify(item)}`);
    },
    toMatch(re) {
      const ok = typeof actual === 'string' && (re instanceof RegExp ? re.test(actual) : actual.includes(String(re)));
      check(ok, `Expected ${JSON.stringify(actual)} ${negated ? 'not ' : ''}to match ${String(re)}`);
    },
    toHaveLength(len) {
      check(actual != null && actual.length === len, `Expected length ${actual?.length} ${negated ? 'not ' : ''}to be ${len}`);
    },
    toThrow(expected) {
      let threw = false;
      let err;
      try {
        actual();
      } catch (e) {
        threw = true;
        err = e;
      }
      if (!threw) {
        check(false, `Expected function ${negated ? 'not ' : ''}to throw`);
        return;
      }
      if (expected === undefined) {
        check(true, 'Expected function not to throw');
        return;
      }
      let ok = false;
      if (typeof expected === 'function') {
        ok = err instanceof expected;
      } else if (expected instanceof RegExp) {
        ok = expected.test(err?.message ?? String(err));
      } else if (typeof expected === 'string') {
        ok = (err?.message ?? String(err)).includes(expected);
      }
      check(ok, `Unexpected thrown error: ${String(err)}`);
    },
  };
  return matchers;
}

export function expect(actual) {
  return makeMatchers(actual, false);
}

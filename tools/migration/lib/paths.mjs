// paths.mjs — Read-only guard towards the analyzed repos + resolver/writer of the artifacts.
//
// Invariant: NO write of the migration tooling may fall inside an analyzed repo.
// Every write goes through a sanctioned writer (`guard.writeArtifact` /
// `guard.writeText`) that resolves the path under `<factoryRoot>/<artifactsHome>/<slug>/`
// and verifies it before touching the filesystem. Fail-closed: it throws, it does not return.
//
// Compared to the original of the derived factory, the forbidden root is no longer a constant
// (`code_repos/`): it is the list of the repos passed to the analysis. Comparisons happen on
// REAL paths (symlinks resolved), so a link in the artifacts directory that points
// inside an analyzed repo does not open an escape route.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ARTIFACT_FILES, ARTIFACT_KINDS } from './schema.mjs';

const LIB_DIR = path.dirname(fileURLToPath(import.meta.url));

/** Root of the factory that hosts the tool: `tools/migration/lib/` -> 3 levels up. */
export const FACTORY_ROOT = path.resolve(LIB_DIR, '..', '..', '..');

/** Default artifacts directory, relative to the factory root. */
export const DEFAULT_ARTIFACTS_HOME = 'migration';

/** Guard violation. Fail-closed: it throws, it does not return. */
export class ReadOnlyViolationError extends Error {
  constructor(message, target) {
    super(message);
    this.name = 'ReadOnlyViolationError';
    this.target = target;
  }
}

/**
 * Real path of `p` even if it does not exist yet: resolves the nearest existing
 * ancestor with realpath and reattaches the tail. Needed to compare paths with symlinks
 * (macOS: /tmp -> /private/tmp) and to intercept links that leave the root.
 */
export function realish(p) {
  const abs = path.resolve(p);
  let head = abs;
  const tail = [];
  while (!fs.existsSync(head)) {
    const parent = path.dirname(head);
    if (parent === head) break;
    tail.unshift(path.basename(head));
    head = parent;
  }
  let real = head;
  try {
    real = fs.realpathSync.native(head);
  } catch {
    real = head;
  }
  return path.join(real, ...tail);
}

/** True se `child` e' dentro `parent` o coincide. */
export function isInsideOrEqual(childAbs, parentAbs) {
  const rel = path.relative(parentAbs, childAbs);
  return rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel));
}

/** True se `child` e' strettamente dentro `parent`. */
function isStrictlyInside(childAbs, parentAbs) {
  const rel = path.relative(parentAbs, childAbs);
  return rel !== '' && !rel.startsWith('..') && !path.isAbsolute(rel);
}

/**
 * Slug di output sicuro: un solo segmento, niente traversal, separatori o NUL.
 * @param {string} slug
 */
export function sanitizeSlug(slug) {
  if (!slug || typeof slug !== 'string') throw new TypeError('slug mancante');
  const s = slug.trim();
  if (s === '' || s === '.' || s === '..' || /[\\/]/.test(s) || s.includes('\0')) {
    throw new ReadOnlyViolationError(`slug non valido (traversal/separatori): "${slug}"`, slug);
  }
  return s;
}

/**
 * Create the guard for an analysis session.
 *
 * @param {Object} opts
 * @param {string} [opts.factoryRoot]    root of the factory (default: the one that hosts the tool).
 * @param {string} [opts.artifactsHome]  artifacts directory, relative to the factory (default `migration`).
 * @param {string[]} [opts.analyzedRoots] analyzed repos: FORBIDDEN destinations for every write.
 * @returns guard
 * @throws {ReadOnlyViolationError} if the configuration itself is unsafe
 *         (artifacts outside the factory, or inside/above an analyzed repo).
 */
export function createGuard(opts = {}) {
  const factoryRoot = realish(opts.factoryRoot ?? FACTORY_ROOT);
  const home = opts.artifactsHome ?? DEFAULT_ARTIFACTS_HOME;
  if (typeof home !== 'string' || home.trim() === '') {
    throw new ReadOnlyViolationError('artifacts_home vuoto', home);
  }
  const artifactsRoot = realish(path.resolve(factoryRoot, home));
  const analyzedRoots = (opts.analyzedRoots ?? []).map((r) => realish(r));

  if (!isStrictlyInside(artifactsRoot, factoryRoot)) {
    throw new ReadOnlyViolationError(
      `artifacts_home deve stare dentro la factory (${factoryRoot}); risolto in ${artifactsRoot}`,
      artifactsRoot,
    );
  }
  for (const root of analyzedRoots) {
    if (isInsideOrEqual(artifactsRoot, root)) {
      throw new ReadOnlyViolationError(
        `artifacts_home (${artifactsRoot}) cade dentro un repo analizzato (${root}): ` +
          'gli artefatti vanno factory-side, mai nel repo che si legge. ' +
          'Se il repo analizzato e\' la factory stessa, analizzane una sottodirectory o un worktree.',
        artifactsRoot,
      );
    }
  }

  const label = (abs) => {
    const rel = path.relative(factoryRoot, abs);
    return rel.startsWith('..') ? abs : rel;
  };

  /** True if the (resolved) candidate falls inside an analyzed repo. */
  function isForbidden(candidate) {
    const abs = realish(path.resolve(factoryRoot, candidate));
    return analyzedRoots.some((r) => isInsideOrEqual(abs, r));
  }

  /** GUARD 1 — vieta qualunque scrittura dentro un repo analizzato. */
  function assertNotInAnalyzed(candidate, ctx = {}) {
    if (typeof candidate !== 'string' || candidate.length === 0) {
      throw new TypeError('path di scrittura mancante o non stringa');
    }
    const abs = realish(path.resolve(factoryRoot, candidate));
    const hit = analyzedRoots.find((r) => isInsideOrEqual(abs, r));
    if (hit) {
      throw new ReadOnlyViolationError(
        `scrittura vietata dentro un repo analizzato (${ctx.op ?? 'write'} -> ${abs}; repo ${hit}). ` +
          'Il tooling di migrazione legge i repo in sola lettura; gli output vanno in artifacts_home.',
        abs,
      );
    }
    return abs;
  }

  /** GUARD 2 — un output ammesso sta dentro artifacts_home E fuori dai repo analizzati. */
  function assertWritableOutput(candidate, ctx = {}) {
    const abs = assertNotInAnalyzed(candidate, ctx);
    if (!isStrictlyInside(abs, artifactsRoot)) {
      throw new ReadOnlyViolationError(
        `output fuori dalla radice consentita ${label(artifactsRoot)} (${ctx.op ?? 'write'} -> ${label(abs)})`,
        abs,
      );
    }
    return abs;
  }

  /** Canonical path of an artifact: `<artifactsRoot>/<slug>/<file>`. */
  function resolveOutputPath(slug, kind) {
    if (!ARTIFACT_KINDS.includes(kind)) {
      throw new TypeError(`tipo di artefatto non valido: ${kind} (attesi ${ARTIFACT_KINDS.join('|')})`);
    }
    const abs = path.join(artifactsRoot, sanitizeSlug(slug), ARTIFACT_FILES[kind]);
    return assertWritableOutput(abs, { op: `resolveOutput:${kind}` });
  }

  /** Path of a free file (.md report) in the slug folder. */
  function resolveSlugFile(slug, fileName) {
    const name = sanitizeSlug(fileName);
    return assertWritableOutput(path.join(artifactsRoot, sanitizeSlug(slug), name), { op: 'resolveSlugFile' });
  }

  /** L'unico punto che chiama fs.write*. */
  function guardedWriteFileSync(candidate, data, ctx = {}) {
    const abs = assertWritableOutput(candidate, ctx);
    fs.mkdirSync(path.dirname(abs), { recursive: true });
    // Recheck after mkdir: a directory created in the meantime as a symlink must not pass.
    assertWritableOutput(abs, ctx);
    fs.writeFileSync(abs, data);
    return abs;
  }

  function writeArtifact(slug, kind, payload) {
    const abs = resolveOutputPath(slug, kind);
    return guardedWriteFileSync(abs, JSON.stringify(payload, null, 2) + '\n', { op: `writeArtifact:${kind}` });
  }

  function writeText(slug, fileName, text) {
    return guardedWriteFileSync(resolveSlugFile(slug, fileName), text, { op: 'writeText' });
  }

  return {
    factoryRoot,
    artifactsRoot,
    analyzedRoots,
    isForbidden,
    assertNotInAnalyzed,
    assertWritableOutput,
    resolveOutputPath,
    resolveSlugFile,
    guardedWriteFileSync,
    writeArtifact,
    writeText,
  };
}

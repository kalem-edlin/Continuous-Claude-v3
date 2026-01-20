/**
 * Cross-platform OPC directory resolution for hooks.
 *
 * Supports running Claude Code in any directory by:
 * 1. Loading ~/.claude/.env for CLAUDE_OPC_DIR (wizard sets this)
 * 2. Checking CLAUDE_OPC_DIR environment variable (global setup)
 * 3. Falling back to ${CLAUDE_PROJECT_DIR}/opc (local setup)
 * 4. Gracefully degrading if neither exists
 */

import { existsSync, readFileSync } from 'fs';
import { join } from 'path';

// Track if we've loaded the global .env to avoid repeated file reads
let globalEnvLoaded = false;

/**
 * Load environment variables from ~/.claude/.env if it exists.
 * This provides CLAUDE_OPC_DIR when running from any project.
 */
function loadGlobalEnv(): void {
  if (globalEnvLoaded) return;
  globalEnvLoaded = true;

  const homeDir = process.env.HOME || process.env.USERPROFILE || '';
  if (!homeDir) return;

  const envPath = join(homeDir, '.claude', '.env');
  if (!existsSync(envPath)) return;

  try {
    const content = readFileSync(envPath, 'utf-8');
    for (const line of content.split('\n')) {
      const trimmed = line.trim();
      // Skip comments and empty lines
      if (!trimmed || trimmed.startsWith('#')) continue;

      const eqIndex = trimmed.indexOf('=');
      if (eqIndex === -1) continue;

      const key = trimmed.substring(0, eqIndex).trim();
      let value = trimmed.substring(eqIndex + 1).trim();

      // Remove surrounding quotes if present
      if ((value.startsWith('"') && value.endsWith('"')) ||
          (value.startsWith("'") && value.endsWith("'"))) {
        value = value.slice(1, -1);
      }

      // Only set if not already in environment (don't override explicit settings)
      if (!process.env[key]) {
        process.env[key] = value;
      }
    }
  } catch {
    // Silently ignore errors - .env loading is optional
  }
}

/**
 * Get the OPC directory path, or null if not available.
 *
 * Resolution order:
 * 1. CLAUDE_OPC_DIR env var (from ~/.claude/.env or explicit)
 * 2. ${CLAUDE_PROJECT_DIR}/opc (for running within CC project)
 * 3. ${CWD}/opc (fallback)
 * 4. ~/.claude (global installation - scripts at ~/.claude/scripts/)
 *
 * @returns Path to opc directory, or null if not found
 */
export function getOpcDir(): string | null {
  // Load ~/.claude/.env first to get CLAUDE_OPC_DIR
  loadGlobalEnv();

  // 1. Try env var (works when hooks are installed globally)
  const envOpcDir = process.env.CLAUDE_OPC_DIR;
  if (envOpcDir && existsSync(envOpcDir)) {
    return envOpcDir;
  }

  // 2. Try project-relative path
  const projectDir = process.env.CLAUDE_PROJECT_DIR || process.cwd();
  const localOpc = join(projectDir, 'opc');
  if (existsSync(localOpc)) {
    return localOpc;
  }

  // 3. Try global ~/.claude (where wizard installs scripts)
  // Scripts are at ~/.claude/scripts/core/, so we use ~/.claude as base
  const homeDir = process.env.HOME || process.env.USERPROFILE || '';
  if (homeDir) {
    const globalClaude = join(homeDir, '.claude');
    const globalScripts = join(globalClaude, 'scripts', 'core');
    if (existsSync(globalScripts)) {
      return globalClaude;
    }
  }

  // 4. Not available
  return null;
}

/**
 * Get OPC directory or exit gracefully if not available.
 *
 * Use this in hooks that require OPC infrastructure.
 * If OPC is not available, outputs {"result": "continue"} and exits,
 * allowing the hook to be a no-op in non-CC projects.
 *
 * @returns Path to opc directory (never null - exits if not found)
 */
export function requireOpcDir(): string {
  const opcDir = getOpcDir();
  if (!opcDir) {
    // Graceful degradation - hook becomes no-op
    console.log(JSON.stringify({ result: "continue" }));
    process.exit(0);
  }
  return opcDir;
}

/**
 * Check if OPC infrastructure is available.
 *
 * Use this for optional OPC features that should silently skip
 * when running outside a Continuous-Claude environment.
 *
 * @returns true if OPC directory exists and is accessible
 */
export function hasOpcDir(): boolean {
  return getOpcDir() !== null;
}

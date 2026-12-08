/**
 * Magazine Deck — a Host plugin that turns images plus copy into an
 * art-magazine style PowerPoint deck.
 *
 * Two entry points share one engine:
 *  - the `magazine_deck` tool (agent-driven),
 *  - the `deck` command (the drag-and-drop panel calls it through the commands Remote).
 *
 * The visual engine lives in ./deck (Python + python-pptx + Pillow).
 */

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SCRIPT = path.join(HERE, 'deck', 'make_deck.py')

export const name = 'magazine-deck'
export const inject = ['tools', 'commands', 'subprocess', 'workingDirectory']

const THEMES = ['paper', 'mono', 'moss', 'clay', 'night']
const LAYOUTS = ['auto', 'split', 'full', 'grid', 'quote', 'text', 'stats']

const SECTION_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  properties: {
    title: { type: 'string', description: 'Chinese heading of the section.' },
    en: { type: 'string', description: 'English heading, shown small below the Chinese one.' },
    no: { type: 'string', description: 'Section numeral such as "01". Assigned in order when omitted.' },
    label: { type: 'string', description: 'Small caps kicker above the heading, e.g. CHAPTER ONE.' },
    lead: { type: 'string', description: 'One or two lead sentences, set larger than the body.' },
    body: {
      type: 'string',
      description: 'Body copy. Use a blank line between paragraphs; each paragraph becomes one block.',
    },
    quote: { type: 'string', description: 'Pull quote text; use instead of body for a quote page.' },
    quote_en: { type: 'string', description: 'English translation of the pull quote.' },
    by: { type: 'string', description: 'Quote attribution, e.g. ALDO ROSSI · 1966.' },
    images: {
      type: 'array',
      description: 'Images for this section; one becomes a split or full page, two to four a grid.',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['path'],
        properties: {
          path: { type: 'string', description: 'Image file path (absolute, or relative to the working directory).' },
          caption: { type: 'string', description: 'Small caption printed under the photo.' },
          mode: { type: 'string', enum: ['color', 'muted', 'warm', 'mono', 'dim'], description: 'Tonal treatment for this photo.' },
        },
      },
    },
    stats: {
      type: 'array',
      description: 'Two to four key numbers for a dark numbers page.',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['value'],
        properties: {
          value: { type: 'string', description: 'The number itself, e.g. "1500".' },
          unit: { type: 'string', description: 'Unit or short suffix printed under the number.' },
          label: { type: 'string', description: 'Small caps label.' },
          note: { type: 'string', description: 'One short explanatory line.' },
        },
      },
    },
    layout: { type: 'string', enum: LAYOUTS, description: 'Force a page type; omit to let the builder choose from the content.' },
    divider: { type: 'boolean', description: 'Insert a full-bleed chapter divider before this section.' },
  },
}

const CLOSING_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  properties: {
    title: { type: 'string', description: 'Closing headline, e.g. 谢谢观看.' },
    title_en: { type: 'string', description: 'English closing line.' },
    note: { type: 'string', description: 'Short colophon or credit line.' },
    contact: { type: 'array', items: { type: 'string' }, description: 'One or two contact lines.' },
    image: { type: 'string', description: 'Optional closing image path.' },
  },
}

const COVER_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  properties: {
    image: { type: 'string', description: 'Cover photograph path; omit for a typographic cover.' },
    layout: { type: 'string', enum: ['framed', 'full', 'plain'], description: 'framed = photo on the right half, full = full-bleed photo, plain = type only.' },
    lead: { type: 'string', description: 'Two or three lines of cover copy under the title.' },
  },
}

const PARAMETERS = {
  type: 'object',
  additionalProperties: false,
  required: ['out', 'sections'],
  properties: {
    out: { type: 'string', description: 'Destination .pptx path. Relative paths resolve against the working directory.' },
    title: { type: 'string', description: 'Deck title, e.g. 安静的建造.' },
    title_en: { type: 'string', description: 'English title, e.g. Building Quietly.' },
    kicker: { type: 'string', description: 'Small caps line on the cover, e.g. ARANYA / SPACE & LIGHT.' },
    issue: { type: 'string', description: 'Issue or date line, e.g. ISSUE 01 — 2026 SPRING.' },
    author: { type: 'string', description: 'Credits line printed on the closing page.' },
    short_title: { type: 'string', description: 'Running footer text. Defaults to the title.' },
    theme: { type: 'string', enum: THEMES, description: 'paper (warm off-white, default), mono (graphite), moss, clay, night (dark).' },
    accent: { type: 'string', description: 'Accent colour as #RRGGBB; defaults to the theme accent.' },
    cover: COVER_SCHEMA,
    toc_image: { type: 'string', description: 'Portrait image for the contents page (optional).' },
    contents: { type: 'boolean', description: 'Include a contents page; defaults to true when there are two or more sections.' },
    sections: {
      type: 'array',
      description: 'The deck, section by section. Order is preserved; pages are laid out from the content of each section.',
      items: SECTION_SCHEMA,
    },
    closing: CLOSING_SCHEMA,
  },
}

const OUTPUT_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['path', 'slides', 'theme', 'pages'],
  properties: {
    path: { type: 'string' },
    slides: { type: 'integer' },
    theme: { type: 'string' },
    pages: { type: 'array', items: { type: 'string' } },
  },
}

/** Collect a spawned process' stdout/stderr text. */
function collected(handle) {
  const read = (reader) => {
    if (!reader) return ''
    try {
      return reader.readFrom(0).text
    } catch {
      return ''
    }
  }
  return { stdout: read(handle.collected.stdout), stderr: read(handle.collected.stderr) }
}

async function spawnCollect(ctx, spec, signal) {
  const handle = ctx.subprocess.spawn({ ...spec, signal })
  const outcome = await handle.done
  return { ...outcome, ...collected(handle) }
}

function runtimePythons() {
  const home = process.env.USERPROFILE || process.env.HOME
  if (!home) return []
  const base = path.join(home, '.dsh', 'dsh-runtimes')
  const exe = process.platform === 'win32' ? path.join('dependencies', 'python', 'python.exe') : path.join('dependencies', 'python', 'bin', 'python3')
  let entries = []
  try {
    entries = fs.readdirSync(base)
  } catch {
    return []
  }
  return entries
    .map((entry) => path.join(base, entry, exe))
    .filter((candidate) => fs.existsSync(candidate))
    .sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)
}

async function probe(ctx, executable, signal) {
  try {
    const result = await spawnCollect(ctx, {
      argv: [executable, '-c', 'import pptx, PIL; print("ok")'],
      cwd: HERE,
      stdio: { stdin: 'ignore', stdout: { maxBytes: 4000 }, stderr: { maxBytes: 4000 } },
      graceMs: 1000,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
    }, signal)
    return result.exitCode === 0 && result.stdout.includes('ok')
  } catch {
    return false
  }
}

async function findPython(ctx, signal) {
  const candidates = []
  if (process.env.DSH_MAGAZINE_PYTHON) candidates.push(process.env.DSH_MAGAZINE_PYTHON)
  candidates.push(...runtimePythons())
  candidates.push('python3', 'python', 'py')
  const tried = []
  for (const candidate of candidates) {
    let executable = candidate
    if (!path.isAbsolute(candidate)) {
      try {
        executable = await ctx.subprocess.resolveExecutable(candidate, undefined, signal)
      } catch {
        continue
      }
    }
    tried.push(executable)
    if (await probe(ctx, executable, signal)) return executable
  }
  throw new Error(
    'No Python interpreter with python-pptx and Pillow was found. '
    + `Tried: ${tried.join(', ') || '(none)'}. `
    + 'Set DSH_MAGAZINE_PYTHON to a suitable python executable.',
  )
}

/** Resolve an uploaded image reference to a file the builder can read. */
function attachmentPath(ctx, ref) {
  if (!ref || typeof ref !== 'object') return undefined
  try {
    const viaService = ctx.get('attachments')?.imageHostPath?.(ref)
    if (viaService && fs.existsSync(viaService)) return viaService
  } catch {
    /* the attachment service is optional for path-only specs */
  }
  const sha = ref.sha256 || ref.hash
  if (typeof sha !== 'string' || !/^[0-9a-f]{64}$/i.test(sha)) return undefined
  const home = process.env.USERPROFILE || process.env.HOME
  if (!home) return undefined
  const candidate = path.join(home, '.dsh', 'attachments', 'v1', 'objects', sha.slice(0, 2).toLowerCase(), sha.toLowerCase())
  return fs.existsSync(candidate) ? candidate : undefined
}

/** Replace `{ ref }` image entries with host paths, recursively over the spec. */
function resolveRefs(ctx, spec) {
  const fix = (image) => {
    if (!image || typeof image !== 'object') return image
    if (typeof image.path === 'string' && image.path) return image
    if (image.ref) {
      const resolved = attachmentPath(ctx, image.ref)
      if (!resolved) throw new Error('a dropped image could not be resolved to a file path; re-drop it and retry')
      return { ...image, path: resolved, ref: undefined }
    }
    return image
  }
  const out = { ...spec }
  if (out.cover && typeof out.cover === 'object') {
    const cover = { ...out.cover }
    if (cover.ref) {
      const resolved = attachmentPath(ctx, cover.ref)
      if (!resolved) throw new Error('the cover image could not be resolved; re-drop it and retry')
      cover.image = resolved
      delete cover.ref
    }
    out.cover = cover
  }
  if (Array.isArray(out.sections)) {
    out.sections = out.sections.map((section) => ({
      ...section,
      images: Array.isArray(section.images) ? section.images.map(fix) : section.images,
    }))
  }
  return out
}

/** Run the Python builder for one normalized spec. */
async function runDeck(ctx, { spec, outPath, cwd, signal }) {
  const python = await findPython(ctx, signal)
  const specPath = path.join(path.dirname(outPath), `.magazine-deck-${Date.now()}.json`)
  fs.mkdirSync(path.dirname(specPath), { recursive: true })
  fs.writeFileSync(specPath, JSON.stringify(spec, null, 2), 'utf8')
  try {
    const result = await spawnCollect(ctx, {
      argv: [python, SCRIPT, '--spec', specPath, '--out', outPath],
      cwd,
      stdio: { stdin: 'ignore', stdout: { maxBytes: 200000 }, stderr: { maxBytes: 200000 } },
      graceMs: 4000,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
    }, signal)
    const stdout = result.stdout.trim()
    const stderrTail = result.stderr.trim().split('\n').slice(-12).join('\n')
    let parsed = null
    try {
      parsed = JSON.parse(stdout.split('\n').filter(Boolean).pop() || '')
    } catch {
      parsed = null
    }
    if (!parsed || parsed.ok !== true) {
      throw new Error(`magazine deck build failed (exit ${result.exitCode}): ${parsed?.error || stderrTail || stdout || 'no output'}`)
    }
    return { path: parsed.path, slides: parsed.slides, theme: parsed.theme, pages: parsed.pages }
  } finally {
    try {
      fs.unlinkSync(specPath)
    } catch {
      /* spec cleanup is best effort */
    }
  }
}

function normalizeOut(out, cwd) {
  const target = path.isAbsolute(out) ? out : path.resolve(cwd, out)
  if (!target.toLowerCase().endsWith('.pptx')) throw new Error('output path must end with .pptx')
  return target
}

function specFromToolArgs(args) {
  return {
    title: args.title,
    title_en: args.title_en,
    kicker: args.kicker,
    issue: args.issue,
    author: args.author,
    short_title: args.short_title,
    theme: args.theme,
    accent: args.accent,
    cover: args.cover,
    toc_image: args.toc_image,
    contents: args.contents,
    sections: args.sections,
    closing: args.closing,
  }
}

export function apply(ctx) {
  ctx.tools.register({
    name: 'magazine_deck',
    timeoutMs: 240000,
    description:
      'Build an art-magazine style PowerPoint (.pptx) from photographs plus copy, in one call. '
      + 'Use it whenever the user supplies images and text and wants a deck, brochure-like presentation, brand book, '
      + 'portfolio, or 艺术杂志感 PPT: pass the image paths and the copy, and the page types (cover, contents, chapter divider, '
      + 'photo-and-text spread, full-bleed photo, photo grid, pull-quote, numbers page, closing) are chosen from the content. '
      + 'Output uses an editorial grid: warm paper, hairline rules, bilingual small-caps labels, serif display type, page numbers. '
      + 'Keep the copy close to what the user wrote; split it into sections with a blank line between paragraphs. '
      + 'After the call, declare the returned path with the present tool so the user can open it.',
    parameters: PARAMETERS,
    output: {
      schema: OUTPUT_SCHEMA,
      render: (_args, value) => [{
        type: 'text',
        text: `Built ${value.slides} slides at ${value.path} (theme: ${value.theme}; pages: ${value.pages.join(', ')}).`,
      }],
    },
    async execute(args, exec) {
      const cwd = await ctx.workingDirectory.ensure(exec.agent, exec.signal)
      const outPath = normalizeOut(args.out, cwd)
      return runDeck(ctx, { spec: specFromToolArgs(args), outPath, cwd, signal: exec.signal })
    },
  })

  ctx.commands.register({
    name: 'deck',
    description: 'Generate an art-magazine PPT from the drag-and-drop panel payload.',
    recordInput: false,
    async handler({ agent, rawInput, signal }) {
      let payload
      try {
        payload = JSON.parse(rawInput.trim())
      } catch {
        return { kind: 'error', text: 'deck: 面板数据无法解析，请重新打开面板再试。' }
      }
      try {
        const cwd = await ctx.workingDirectory.ensure(agent, signal)
        const outPath = normalizeOut(payload.out || 'out/magazine-deck.pptx', cwd)
        const spec = resolveRefs(ctx, payload.spec || {})
        const result = await runDeck(ctx, { spec, outPath, cwd, signal })
        const relative = path.relative(cwd, result.path) || result.path
        return {
          kind: 'success',
          text: `已生成 ${result.slides} 页 · ${result.theme} 主题 → ${relative}`,
        }
      } catch (error) {
        return { kind: 'error', text: `deck: ${error instanceof Error ? error.message : String(error)}` }
      }
    },
  })
}

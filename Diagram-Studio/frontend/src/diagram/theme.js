// A theme is a plain object of resolved colours, fonts and a few shape rules, so the same renderer can draw the
// on-screen diagram and the exported SVG/PNG. A *style* (editorial, drawio, visio) is a look; each style has a light
// and a dark *mode*. getTheme(style, mode) returns the resolved object.
//
// Per-kind node looks live in theme.kinds ({ fill, stroke, width, dash, ink, sub, subOpacity }), so the renderer never
// hard-codes a colour for a node kind. Fonts are part of the theme because layout measures text with them.

export const FONT = {
  sans: "Geist, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif",
  serif: "'Instrument Serif', ui-serif, Georgia, serif",
  mono: "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
}

const HELVETICA = "Helvetica, Arial, 'Helvetica Neue', sans-serif"
const SEGOE = "'Segoe UI', Calibri, 'Helvetica Neue', Arial, sans-serif"

export const TYPE = {
  title: 30,
  subtitle: 13,
  kicker: 10,
  node: 13,
  sub: 10.5,
  edge: 10.5,
  group: 10,
}

// Line heights for text inside nodes
export const LINE = { label: 16, sub: 14 }

export const STYLES = [
  { id: 'editorial', label: 'Editorial' },
  { id: 'drawio', label: 'draw.io' },
  { id: 'visio', label: 'Visio' },
  { id: 'notion', label: 'Notion' },
  { id: 'cloud', label: 'Cloud vendor' },
]

// ---------- editorial: one accent, hairlines, serif titles ----------

function editorial(mode, c) {
  return {
    ...c,
    style: 'editorial',
    mode,
    id: `editorial-${mode}`,
    fonts: FONT,
    embedFonts: true,
    radius: 8,
    outlineRadius: 10,
    edgeRadius: 6,
    edgeWidth: 1,
    arrow: 'open',
    kicker: true,
    title: { family: FONT.serif, size: 30, weight: 400, y: 44, subY: 68 },
    frame: { head: 72, headSub: 92 },
    titleRule: { color: c.rule, width: 1 },
    grid: null,
    border: null,
    dot: { fill: c.paper, stroke: c.line },
    dotFocal: { fill: c.accent, stroke: c.accent },
    kinds: {
      default: { fill: c.paper, stroke: c.line, ink: c.ink, sub: c.muted },
      focal: { fill: c.accentSoft, stroke: c.accent, ink: c.ink, sub: c.muted },
      muted: { fill: 'none', stroke: c.rule, ink: c.muted, sub: c.muted },
      external: { fill: c.paper, stroke: c.line, dash: '4 3', ink: c.ink, sub: c.muted },
      store: { fill: c.paper, stroke: c.line, ink: c.ink, sub: c.muted },
      start: { fill: c.ink, stroke: c.ink, ink: c.paper, sub: c.paper, subOpacity: 0.8 },
      end: { fill: c.paper, stroke: c.ink, width: 1.5, ink: c.ink, sub: c.muted },
      decision: { fill: c.paper, stroke: c.line, ink: c.ink, sub: c.muted },
    },
    group: {
      fill: [c.panel, c.paper],
      stroke: c.rule,
      dash: undefined,
      radius: 10,
      header: null,
      label: { family: FONT.mono, size: 10, weight: 400, spacing: '0.1em', upper: true, ink: c.muted, x: 14, y: 24 },
    },
  }
}

// ---------- draw.io: white grid canvas, pastel fills with a darker outline of the same hue ----------

function drawio(mode, c, kinds) {
  return {
    ...c,
    style: 'drawio',
    mode,
    id: `drawio-${mode}`,
    fonts: { sans: HELVETICA, serif: HELVETICA, mono: HELVETICA },
    embedFonts: false,
    radius: 6,
    outlineRadius: 8,
    edgeRadius: 0,
    edgeWidth: 1.25,
    arrow: 'filled',
    kicker: false,
    title: { family: HELVETICA, size: 20, weight: 700, y: 30, subY: 52 },
    frame: { head: 56, headSub: 76 },
    titleRule: null,
    grid: c.grid,
    border: null,
    dot: { fill: kinds.default.fill, stroke: kinds.default.stroke },
    dotFocal: { fill: kinds.focal.fill, stroke: kinds.focal.stroke },
    kinds,
    group: {
      fill: [c.panel, c.paper],
      stroke: c.groupStroke,
      dash: '5 4',
      radius: 8,
      header: null,
      label: { family: HELVETICA, size: 12, weight: 700, spacing: '0', upper: false, ink: c.ink, x: 12, y: 24 },
    },
  }
}

// ---------- Visio: solid theme-coloured shapes with white text, square corners, container header bars ----------

function visio(mode, c, kinds) {
  return {
    ...c,
    style: 'visio',
    mode,
    id: `visio-${mode}`,
    fonts: { sans: SEGOE, serif: SEGOE, mono: SEGOE },
    embedFonts: false,
    radius: 0,
    outlineRadius: 2,
    edgeRadius: 0,
    edgeWidth: 1.25,
    arrow: 'filled',
    kicker: false,
    title: { family: SEGOE, size: 22, weight: 600, y: 32, subY: 54 },
    frame: { head: 68, headSub: 88 },
    titleRule: { color: c.titleRule, width: 2 },
    grid: null,
    border: c.rule,
    dot: { fill: kinds.default.fill, stroke: kinds.default.stroke },
    dotFocal: { fill: kinds.focal.fill, stroke: kinds.focal.stroke },
    kinds,
    group: {
      fill: [c.panel, c.paper],
      stroke: c.groupStroke,
      dash: undefined,
      radius: 0,
      header: { height: 28, fill: [c.headerFill, c.headerFillAlt] },
      label: { family: SEGOE, size: 12, weight: 600, spacing: '0', upper: false, ink: c.headerInk, x: 12, y: 18 },
    },
  }
}

// ---------- Notion: warm white page, soft tinted blocks with a hairline border, big radius, bold sans title ----------

const NOTION_SANS =
  "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI Variable', 'Segoe UI', Helvetica, Arial, sans-serif"
const NOTION_MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

function notion(mode, c, kinds) {
  return {
    ...c,
    style: 'notion',
    mode,
    id: `notion-${mode}`,
    fonts: { sans: NOTION_SANS, serif: NOTION_SANS, mono: NOTION_MONO },
    embedFonts: false,
    radius: 8,
    outlineRadius: 10,
    edgeRadius: 8,
    edgeWidth: 1.25,
    arrow: 'open',
    kicker: false,
    title: { family: NOTION_SANS, size: 28, weight: 700, y: 36, subY: 60 },
    frame: { head: 64, headSub: 84 },
    titleRule: null,
    grid: null,
    border: null,
    dot: { fill: kinds.default.fill, stroke: kinds.default.stroke },
    dotFocal: { fill: kinds.focal.fill, stroke: kinds.focal.stroke },
    kinds,
    group: {
      fill: [c.panel, c.paper],
      stroke: c.rule,
      dash: undefined,
      radius: 12,
      header: null,
      label: { family: NOTION_SANS, size: 12, weight: 600, spacing: '0', upper: false, ink: c.muted, x: 14, y: 24 },
    },
  }
}

// ---------- Cloud vendor (AWS-like): white tiles with an icon badge, flat dark arrows, coloured container borders ----------

const CLOUD_SANS = "Arial, 'Helvetica Neue', Helvetica, sans-serif"

function cloud(mode, c, kinds, badges) {
  return {
    ...c,
    style: 'cloud',
    mode,
    id: `cloud-${mode}`,
    fonts: { sans: CLOUD_SANS, serif: CLOUD_SANS, mono: CLOUD_SANS },
    embedFonts: false,
    radius: 4,
    outlineRadius: 6,
    edgeRadius: 0,
    edgeWidth: 1.5,
    arrow: 'filled',
    kicker: false,
    title: { family: CLOUD_SANS, size: 20, weight: 700, y: 30, subY: 52 },
    frame: { head: 60, headSub: 80 },
    titleRule: { color: c.titleRule, width: 3 },
    grid: null,
    border: null,
    dot: { fill: kinds.default.fill, stroke: kinds.default.stroke },
    dotFocal: { fill: kinds.focal.fill, stroke: kinds.focal.stroke },
    kinds,
    badges,
    group: {
      fill: ['none', 'none'],
      // Outer to inner: region (teal, dashed), VPC (purple), subnet (green), then repeat.
      stroke: c.groupStroke,
      dash: ['6 4', undefined, undefined],
      radius: 0,
      header: null,
      tab: { size: 28 },
      label: { family: CLOUD_SANS, size: 12, weight: 700, spacing: '0', upper: false, ink: c.ink, x: 38, y: 19 },
    },
  }
}

const solid = (fill, stroke, ink = '#ffffff', sub = '#ffffff') => ({ fill, stroke, ink, sub, subOpacity: 0.88 })
const pastel = (fill, stroke, ink, sub) => ({ fill, stroke, ink, sub })

const PALETTE = {
  editorial: {
    light: {
      label: 'Light',
      paper: '#faf7f2',
      panel: '#f2eee6',
      ink: '#1c1a17',
      muted: '#6f695f',
      rule: '#ddd6ca',
      line: '#a39b8d',
      accent: '#b4532f',
      accentSoft: '#f6e6dd',
    },
    dark: {
      label: 'Dark',
      paper: '#15130f',
      panel: '#1d1b16',
      ink: '#f1ede4',
      muted: '#a29b8e',
      rule: '#37332c',
      line: '#6d675c',
      accent: '#e0795a',
      accentSoft: '#3a231b',
    },
  },
}

const DRAWIO_LIGHT = {
  label: 'Light',
  paper: '#ffffff',
  panel: '#f5f5f5',
  ink: '#1a1a1a',
  muted: '#666666',
  rule: '#d0d0d0',
  line: '#333333',
  accent: '#0b6bcb',
  accentSoft: '#dae8fc',
  grid: '#ececec',
  groupStroke: '#666666',
}

const DRAWIO_DARK = {
  label: 'Dark',
  paper: '#1e1e1e',
  panel: '#272727',
  ink: '#ececec',
  muted: '#a0a0a0',
  rule: '#444444',
  line: '#c8c8c8',
  accent: '#5aa9ff',
  accentSoft: '#1f3a56',
  grid: '#292929',
  groupStroke: '#8c8c8c',
}

const VISIO_LIGHT = {
  label: 'Light',
  paper: '#ffffff',
  panel: '#f7fafd',
  ink: '#262626',
  muted: '#595959',
  rule: '#c8d3e0',
  line: '#41719c',
  accent: '#c55a11',
  accentSoft: '#fbe5d6',
  titleRule: '#2e75b6',
  groupStroke: '#2e75b6',
  headerFill: '#deebf7',
  headerFillAlt: '#e9f1fa',
  headerInk: '#1f4e79',
}

const VISIO_DARK = {
  label: 'Dark',
  paper: '#262626',
  panel: '#2d2d2d',
  ink: '#f2f2f2',
  muted: '#a6a6a6',
  rule: '#44505e',
  line: '#9dc3e6',
  accent: '#f4b183',
  accentSoft: '#4a2a14',
  titleRule: '#5b9bd5',
  groupStroke: '#9dc3e6',
  headerFill: '#1f3b57',
  headerFillAlt: '#27496b',
  headerInk: '#deebf7',
}

const NOTION_LIGHT = {
  label: 'Light',
  paper: '#ffffff',
  panel: '#f7f6f3',
  ink: '#37352f',
  muted: '#787774',
  rule: '#e3e2e0',
  line: '#9b9a97',
  accent: '#2383e2',
  accentSoft: '#e7f3f8',
}

const NOTION_DARK = {
  label: 'Dark',
  paper: '#191919',
  panel: '#202020',
  ink: '#ebebea',
  muted: '#9b9b9b',
  rule: '#373737',
  line: '#6f6f6f',
  accent: '#529cca',
  accentSoft: '#1f282d',
}

const CLOUD_LIGHT = {
  label: 'Light',
  paper: '#ffffff',
  panel: '#f2f3f3',
  ink: '#16191f',
  muted: '#545b64',
  rule: '#d5dbdb',
  line: '#545b64',
  accent: '#d45b07',
  accentSoft: '#fff4e6',
  titleRule: '#ff9900',
  groupStroke: ['#00a4a6', '#8c4fff', '#7aa116'],
}

const CLOUD_DARK = {
  label: 'Dark',
  paper: '#161e2d',
  panel: '#1c2536',
  ink: '#f2f3f3',
  muted: '#aab7b8',
  rule: '#34445c',
  line: '#aab7b8',
  accent: '#ff9900',
  accentSoft: '#3a2a10',
  titleRule: '#ff9900',
  groupStroke: ['#2dbdbf', '#a47bff', '#9dc93b'],
}

// Icon tiles drawn on rectangular nodes. Colours follow the usual cloud service categories.
const CLOUD_BADGES = {
  default: { fill: '#ed7100', glyph: 'chip' },
  focal: { fill: '#dd344c', glyph: 'bolt' },
  muted: { fill: '#879196', glyph: 'ring' },
  external: { fill: '#5a6b86', glyph: 'cloud' },
  store: { fill: '#3f8624', glyph: 'database' },
}

const THEMES = {
  notion: {
    light: notion('light', NOTION_LIGHT, {
      default: pastel('#f7f6f3', '#e3e2e0', '#37352f', '#787774'),
      focal: pastel('#fbecdd', '#efcfae', '#37352f', '#787774'),
      muted: pastel('none', '#e3e2e0', '#9b9a97', '#9b9a97'),
      external: { fill: '#ffffff', stroke: '#c9c8c5', dash: '4 3', ink: '#37352f', sub: '#787774' },
      store: pastel('#edf3ec', '#c7dcc5', '#37352f', '#787774'),
      start: pastel('#e7f3f8', '#b9d9e8', '#37352f', '#787774'),
      end: pastel('#fdebec', '#f0c3c5', '#37352f', '#787774'),
      decision: pastel('#fbf3db', '#ecd9a0', '#37352f', '#787774'),
    }),
    dark: notion('dark', NOTION_DARK, {
      default: pastel('#252525', '#373737', '#ebebea', '#9b9b9b'),
      focal: pastel('#36291f', '#5c4530', '#ebebea', '#9b9b9b'),
      muted: pastel('none', '#373737', '#7f7f7f', '#7f7f7f'),
      external: { fill: '#191919', stroke: '#5a5a5a', dash: '4 3', ink: '#ebebea', sub: '#9b9b9b' },
      store: pastel('#242b26', '#3b5340', '#ebebea', '#9b9b9b'),
      start: pastel('#1f282d', '#34505f', '#ebebea', '#9b9b9b'),
      end: pastel('#332523', '#5e3d3a', '#ebebea', '#9b9b9b'),
      decision: pastel('#372e20', '#5f5030', '#ebebea', '#9b9b9b'),
    }),
  },
  cloud: {
    light: cloud(
      'light',
      CLOUD_LIGHT,
      {
        default: pastel('#ffffff', '#aab7b8', '#16191f', '#545b64'),
        focal: pastel('#fff7ec', '#ec7211', '#16191f', '#545b64'),
        muted: pastel('#f2f3f3', '#d5dbdb', '#687078', '#879196'),
        external: { fill: '#ffffff', stroke: '#879196', dash: '5 4', ink: '#16191f', sub: '#545b64' },
        store: pastel('#ffffff', '#aab7b8', '#16191f', '#545b64'),
        start: solid('#1d8102', '#156001'),
        end: solid('#545b64', '#232f3e'),
        decision: pastel('#fff4d6', '#d69a00', '#16191f', '#545b64'),
      },
      CLOUD_BADGES,
    ),
    dark: cloud(
      'dark',
      CLOUD_DARK,
      {
        default: pastel('#1f2a3d', '#4a5d7a', '#f2f3f3', '#aab7b8'),
        focal: pastel('#3a2a10', '#ec7211', '#f2f3f3', '#aab7b8'),
        muted: pastel('#1a2333', '#34445c', '#879196', '#6f7b85'),
        external: { fill: '#161e2d', stroke: '#879196', dash: '5 4', ink: '#f2f3f3', sub: '#aab7b8' },
        store: pastel('#1f2a3d', '#4a5d7a', '#f2f3f3', '#aab7b8'),
        start: solid('#1d8102', '#5fb34a'),
        end: solid('#545b64', '#aab7b8'),
        decision: pastel('#3b3010', '#d69a00', '#f2f3f3', '#aab7b8'),
      },
      CLOUD_BADGES,
    ),
  },
  editorial: {
    light: editorial('light', PALETTE.editorial.light),
    dark: editorial('dark', PALETTE.editorial.dark),
  },
  drawio: {
    light: drawio('light', DRAWIO_LIGHT, {
      default: pastel('#dae8fc', '#6c8ebf', '#1a1a1a', '#4d4d4d'),
      focal: pastel('#ffe6cc', '#d79b00', '#1a1a1a', '#4d4d4d'),
      muted: pastel('#f5f5f5', '#999999', '#666666', '#808080'),
      external: { fill: '#ffffff', stroke: '#666666', dash: '5 4', ink: '#1a1a1a', sub: '#4d4d4d' },
      store: pastel('#d5e8d4', '#82b366', '#1a1a1a', '#4d4d4d'),
      start: pastel('#e1d5e7', '#9673a6', '#1a1a1a', '#4d4d4d'),
      end: pastel('#f8cecc', '#b85450', '#1a1a1a', '#4d4d4d'),
      decision: pastel('#fff2cc', '#d6b656', '#1a1a1a', '#4d4d4d'),
    }),
    dark: drawio('dark', DRAWIO_DARK, {
      default: pastel('#1f3a56', '#6c8ebf', '#ececec', '#b0b0b0'),
      focal: pastel('#4d3510', '#d79b00', '#ececec', '#b0b0b0'),
      muted: pastel('#2a2a2a', '#707070', '#a0a0a0', '#8a8a8a'),
      external: { fill: '#1e1e1e', stroke: '#8c8c8c', dash: '5 4', ink: '#ececec', sub: '#b0b0b0' },
      store: pastel('#223d24', '#82b366', '#ececec', '#b0b0b0'),
      start: pastel('#3a2c45', '#9673a6', '#ececec', '#b0b0b0'),
      end: pastel('#4a2221', '#b85450', '#ececec', '#b0b0b0'),
      decision: pastel('#4a3f14', '#d6b656', '#ececec', '#b0b0b0'),
    }),
  },
  visio: {
    light: visio('light', VISIO_LIGHT, {
      default: solid('#2e75b6', '#1f4e79'),
      focal: solid('#c55a11', '#843c0b'),
      muted: pastel('#f2f2f2', '#a6a6a6', '#595959', '#7f7f7f'),
      external: { fill: '#ffffff', stroke: '#2e75b6', dash: '4 3', ink: '#262626', sub: '#595959' },
      store: solid('#4472c4', '#2f528f'),
      start: solid('#548235', '#385723'),
      end: solid('#595959', '#262626'),
      decision: pastel('#ffc000', '#bc8c00', '#262626', '#262626'),
    }),
    dark: visio('dark', VISIO_DARK, {
      default: solid('#2e75b6', '#9dc3e6'),
      focal: solid('#c55a11', '#f4b183'),
      muted: pastel('#333333', '#7f7f7f', '#bfbfbf', '#999999'),
      external: { fill: '#262626', stroke: '#9dc3e6', dash: '4 3', ink: '#f2f2f2', sub: '#a6a6a6' },
      store: solid('#4472c4', '#b4c7e7'),
      start: solid('#548235', '#a9d18e'),
      end: solid('#595959', '#bfbfbf'),
      decision: pastel('#ffc000', '#ffe699', '#262626', '#262626'),
    }),
  },
}

/** Resolved theme for a style id and a mode ('light' | 'dark'). Unknown ids fall back to editorial / light. */
export function getTheme(styleId, mode) {
  const style = THEMES[styleId] || THEMES.editorial
  return style[mode] || style.light
}

/** The look of one node kind in a theme. */
export const kindStyle = (t, kind) => t.kinds[kind] || t.kinds.default

export const TYPE_LABELS = {
  architecture: 'Architecture',
  flowchart: 'Flowchart',
  state: 'State',
  sequence: 'Sequence',
  timeline: 'Timeline',
  quadrant: 'Quadrant',
}

import { brotliDecompressSync } from 'node:zlib'

/** Tags that a WOFF2 table directory can name by index (WOFF2 spec, "Table directory format"). */
const KNOWN_TAGS = [
  'cmap', 'head', 'hhea', 'hmtx', 'maxp', 'name', 'OS/2', 'post', 'cvt ', 'fpgm', 'glyf', 'loca', 'prep', 'CFF ',
  'VORG', 'EBDT', 'EBLC', 'gasp', 'hdmx', 'kern', 'LTSH', 'PCLT', 'VDMX', 'vhea', 'vmtx', 'BASE', 'GDEF', 'GPOS',
  'GSUB', 'EBSC', 'JSTF', 'MATH', 'CBDT', 'CBLC', 'COLR', 'CPAL', 'SVG ', 'sbix', 'acnt', 'avar', 'bdat', 'bloc',
  'bsln', 'cvar', 'fdsc', 'feat', 'fmtx', 'fvar', 'gvar', 'hsty', 'just', 'lcar', 'mort', 'morx', 'opbd', 'prop',
  'trak', 'Zapf', 'Silf', 'Glat', 'Gloc', 'Feat', 'Sill',
]

function readBase128(view: DataView, start: number): [number, number] {
  let value = 0
  for (let i = 0; i < 5; i++) {
    const byte = view.getUint8(start + i)
    value = value * 128 + (byte & 0x7f)
    if ((byte & 0x80) === 0) return [value, start + i + 1]
  }
  throw new Error('Bad UIntBase128')
}

/** The set of code points that a WOFF2 font maps to a glyph, read from its cmap table. */
export function woff2CodePoints(file: Uint8Array): Set<number> {
  const view = new DataView(file.buffer, file.byteOffset, file.byteLength)
  if (view.getUint32(0) !== 0x774f4632) throw new Error('Not a WOFF2 file')
  const tableCount = view.getUint16(12)
  const compressedSize = view.getUint32(20)
  let at = 48
  const lengths: Array<{ tag: string; length: number }> = []
  for (let i = 0; i < tableCount; i++) {
    const flags = view.getUint8(at++)
    const index = flags & 0x3f
    let tag = KNOWN_TAGS[index] ?? ''
    if (index === 63) {
      tag = String.fromCharCode(...file.slice(at, at + 4))
      at += 4
    }
    const transformVersion = flags >> 6
    let length: number
    ;[length, at] = readBase128(view, at)
    const transformed = tag === 'glyf' || tag === 'loca' ? transformVersion === 0 : transformVersion !== 0
    if (transformed) [length, at] = readBase128(view, at)
    lengths.push({ tag, length })
  }
  const tables = new Uint8Array(brotliDecompressSync(file.slice(at, at + compressedSize)))
  let offset = 0
  let cmapStart = -1
  for (const { tag, length } of lengths) {
    if (tag === 'cmap') cmapStart = offset
    offset += length
  }
  if (cmapStart < 0) throw new Error('No cmap table')
  return readCmap(new DataView(tables.buffer, tables.byteOffset + cmapStart, tables.byteLength - cmapStart))
}

function readCmap(cmap: DataView): Set<number> {
  const covered = new Set<number>()
  const records = cmap.getUint16(2)
  for (let r = 0; r < records; r++) {
    const platform = cmap.getUint16(4 + r * 8)
    const sub = cmap.getUint32(4 + r * 8 + 4)
    const format = cmap.getUint16(sub)
    if (platform !== 0 && platform !== 3) continue
    if (format === 4) {
      const segments = cmap.getUint16(sub + 6) / 2
      const ends = sub + 14
      const starts = ends + segments * 2 + 2
      const deltas = starts + segments * 2
      const rangeOffsets = deltas + segments * 2
      for (let s = 0; s < segments; s++) {
        const end = cmap.getUint16(ends + s * 2)
        const start = cmap.getUint16(starts + s * 2)
        const delta = cmap.getInt16(deltas + s * 2)
        const rangeOffset = cmap.getUint16(rangeOffsets + s * 2)
        for (let code = start; code <= end && code !== 0xffff; code++) {
          let glyph: number
          if (rangeOffset === 0) glyph = (code + delta) & 0xffff
          else {
            const address = rangeOffsets + s * 2 + rangeOffset + (code - start) * 2
            const raw = cmap.getUint16(address)
            glyph = raw === 0 ? 0 : (raw + delta) & 0xffff
          }
          if (glyph !== 0) covered.add(code)
        }
      }
    } else if (format === 12) {
      const groups = cmap.getUint32(sub + 12)
      for (let g = 0; g < groups; g++) {
        const start = cmap.getUint32(sub + 16 + g * 12)
        const end = cmap.getUint32(sub + 20 + g * 12)
        const glyph = cmap.getUint32(sub + 24 + g * 12)
        if (glyph === 0) continue
        for (let code = start; code <= end; code++) covered.add(code)
      }
    }
  }
  return covered
}

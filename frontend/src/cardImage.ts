import type { PlayerCard } from './recap.ts'

const WIDTH = 1080
const HEIGHT = 1512
const MARGIN = 32
const INK = '#17120f'
const CHALK = '#fff3e4'
const BLAZE = '#ff5a1f'
const FOIL = ['#fffaf0', '#ffd98a', '#ff9d5c', '#ffe7b8', '#ffffff', '#bdf2e6', '#f4ffd2', '#ffffff', '#ffc56b']
/** The same lean as the slanted panels in the app, 12 degrees. */
const LEAN = Math.tan((12 * Math.PI) / 180)

type Side = 'left' | 'right'

/** Draws the player card as a PNG. A canvas looks the same in every browser. */
export async function drawCardImage(card: PlayerCard): Promise<Blob> {
  await Promise.all([
    document.fonts.load('italic 900 100px "Archivo Variable"'),
    document.fonts.load('700 40px "Archivo Variable"'),
  ])
  const canvas = document.createElement('canvas')
  canvas.width = WIDTH
  canvas.height = HEIGHT
  const pen = canvas.getContext('2d')!

  // The rounded corners stay see-through.
  pen.beginPath()
  pen.roundRect(0, 0, WIDTH, HEIGHT, 44)
  pen.clip()
  pen.fillStyle = foil(pen)
  pen.fillRect(0, 0, WIDTH, HEIGHT)

  pen.beginPath()
  pen.roundRect(MARGIN, MARGIN, WIDTH - 2 * MARGIN, HEIGHT - 2 * MARGIN, 18)
  pen.clip()
  drawArt(pen, card)
  drawText(pen, card)

  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('No image'))), 'image/png')
  })
}

function drawArt(pen: CanvasRenderingContext2D, card: PlayerCard) {
  const bottom = 716
  pen.fillStyle = INK
  pen.fillRect(0, 0, WIDTH, HEIGHT)
  slant(pen, BLAZE, -200, 690, 0, bottom)
  slant(pen, BLAZE, 730, 360, 0, bottom)
  slant(pen, foil(pen), 1090, 60, 0, bottom)

  headline(pen, 640)
  const year = String(card.season).slice(-2)
  pen.fillStyle = INK
  pen.fillText(year, 162, 662)
  pen.fillStyle = foil(pen)
  pen.fillText(year, 140, 640)

  pen.fillStyle = INK
  pen.fillRect(0, bottom, WIDTH, HEIGHT)
}

function drawText(pen: CanvasRenderingContext2D, card: PlayerCard) {
  label(pen, String(card.season), 72, 76, 'left', CHALK, INK)
  label(pen, card.result, WIDTH - 72, 76, 'right', INK, CHALK)

  pen.fillStyle = CHALK
  headline(pen, 132)
  fitted(pen, card.name.toUpperCase(), 76, 862, WIDTH - 152)
  label(pen, card.position, 72, 906, 'left', INK, BLAZE)

  const rows = [...card.stats, { label: 'Signature move', value: card.signature }]
  rows.forEach((row, position) => {
    const y = 1056 + position * 76
    pen.fillStyle = CHALK
    pen.textAlign = 'left'
    body(pen, 500)
    pen.fillText(row.label, 76, y)
    pen.textAlign = 'right'
    body(pen, 800)
    pen.fillText(row.value, WIDTH - 76, y)
    pen.textAlign = 'left'
    if (position < rows.length - 1) {
      pen.fillStyle = 'rgb(255 243 228 / 22%)'
      pen.fillRect(76, y + 24, WIDTH - 152, 2)
    }
  })
}

function foil(pen: CanvasRenderingContext2D) {
  const shine = pen.createLinearGradient(0, 0, WIDTH, WIDTH * LEAN)
  const stops = [...FOIL, ...FOIL]
  stops.forEach((color, position) => shine.addColorStop(position / (stops.length - 1), color))
  return shine
}

/** A panel that leans like the italic letters. `x` is its left edge at the bottom. */
function slant(
  pen: CanvasRenderingContext2D,
  fill: string | CanvasGradient,
  x: number,
  width: number,
  top: number,
  bottom: number,
) {
  const lean = (bottom - top) * LEAN
  pen.fillStyle = fill
  pen.beginPath()
  pen.moveTo(x, bottom)
  pen.lineTo(x + lean, top)
  pen.lineTo(x + lean + width, top)
  pen.lineTo(x + width, bottom)
  pen.fill()
}

function label(
  pen: CanvasRenderingContext2D,
  text: string,
  edge: number,
  top: number,
  side: Side,
  color: string,
  background: string,
) {
  headline(pen, 48)
  const words = text.toUpperCase()
  const width = pen.measureText(words).width + 64
  const left = side === 'left' ? edge : edge - width - 72 * LEAN
  slant(pen, background, left, width, top, top + 72)
  pen.fillStyle = color
  pen.fillText(words, left + 38, top + 53)
}

function headline(pen: CanvasRenderingContext2D, size: number) {
  pen.font = `italic 900 ${size}px "Archivo Variable", sans-serif`
  // Safari ignores this and keeps the letters wide, so long text is also fitted.
  pen.fontStretch = 'extra-condensed'
}

function body(pen: CanvasRenderingContext2D, weight: number) {
  pen.font = `${weight} 44px "Archivo Variable", sans-serif`
  pen.fontStretch = 'normal'
}

/** Long names get smaller type instead of running off the card. */
function fitted(pen: CanvasRenderingContext2D, text: string, x: number, y: number, room: number) {
  const width = pen.measureText(text).width
  if (width > room) headline(pen, (132 * room) / width)
  pen.fillText(text, x, y)
}

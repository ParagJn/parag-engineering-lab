import { ensureFonts } from './measure'
import { layoutGraph } from './graphLayout'
import { layoutQuadrant, layoutSequence, layoutTimeline } from './otherLayouts'

/**
 * Turn a validated diagram spec into positioned geometry. Independent of colours, so light / dark switches are free,
 * but text is measured in the style's fonts (`fonts` = theme.fonts), so a style change lays the diagram out again.
 */
export async function layoutDiagram(spec, fonts) {
  await ensureFonts()
  let body
  switch (spec.type) {
    case 'architecture':
    case 'flowchart':
    case 'state':
      body = await layoutGraph(spec, fonts)
      break
    case 'sequence':
      body = layoutSequence(spec, fonts)
      break
    case 'timeline':
      body = layoutTimeline(spec, fonts)
      break
    case 'quadrant':
      body = layoutQuadrant(spec, fonts)
      break
    default:
      throw new Error(`Unknown diagram type '${spec.type}'.`)
  }
  return {
    ...body,
    type: spec.type,
    title: spec.title,
    subtitle: spec.subtitle,
  }
}

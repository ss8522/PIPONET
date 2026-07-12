import { useEffect, useRef } from 'react'
import type { ProjectScale, RouteWaypoint, SegmentHydraulics } from './designApi'

declare global {
  interface Window {
    Cesium: typeof import('cesium')
  }
}

interface Props {
  waypoints: RouteWaypoint[]
  segments?: SegmentHydraulics[]
  selectedIndex: number | null
  selectedSegment: number | null
  drawMode: boolean
  scale?: ProjectScale
  onAddWaypoint: (wp: RouteWaypoint) => void
  onSelectWaypoint: (index: number | null) => void
  onSelectSegment: (index: number | null) => void
}

function heatColor(t: number): string {
  // 0 = steel gray, 1 = industrial purple (head loss intensity)
  const clamped = Math.max(0, Math.min(1, t))
  const r = Math.round(148 + clamped * (109 - 148))
  const g = Math.round(163 - clamped * (163 - 40))
  const b = Math.round(184 + clamped * (217 - 184))
  return `rgb(${r},${g},${b})`
}

export function DesignerMap({
  waypoints,
  segments = [],
  selectedIndex,
  selectedSegment,
  drawMode,
  scale = 'transmission',
  onAddWaypoint,
  onSelectWaypoint,
  onSelectSegment,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const viewerRef = useRef<InstanceType<typeof window.Cesium.Viewer> | null>(null)
  const dsRef = useRef<InstanceType<typeof window.Cesium.CustomDataSource> | null>(null)
  const handlerRef = useRef<InstanceType<typeof window.Cesium.ScreenSpaceEventHandler> | null>(null)
  const callbacks = useRef({ onAddWaypoint, onSelectWaypoint, onSelectSegment, drawMode })
  callbacks.current = { onAddWaypoint, onSelectWaypoint, onSelectSegment, drawMode }

  useEffect(() => {
    if (!containerRef.current || viewerRef.current) return
    const Cesium = window.Cesium
    if (!Cesium) return

    Cesium.Ion.defaultAccessToken = ''
    const viewer = new Cesium.Viewer(containerRef.current, {
      animation: false,
      timeline: false,
      baseLayerPicker: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: true,
      navigationHelpButton: false,
      fullscreenButton: true,
      baseLayer: false,
      terrainProvider: new Cesium.EllipsoidTerrainProvider(),
      infoBox: true,
      selectionIndicator: true,
    })
    viewer.imageryLayers.removeAll()
    viewer.imageryLayers.addImageryProvider(
      new Cesium.UrlTemplateImageryProvider({
        url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        credit: '© OpenStreetMap',
        maximumLevel: 19,
      }),
    )
    viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString('#d7dbe0')
    viewer.scene.backgroundColor = Cesium.Color.fromCssColorString('#c5cad1')

    const ds = new Cesium.CustomDataSource('design-route')
    viewer.dataSources.add(ds)
    dsRef.current = ds
    viewerRef.current = viewer

    viewer.camera.setView({
      destination: Cesium.Cartesian3.fromDegrees(-94.55, 29.95, 220000),
    })

    const handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas)
    handler.setInputAction((movement: { position: unknown }) => {
      const picked = viewer.scene.pick(movement.position as never)
      if (picked?.id?.wpIndex != null) {
        callbacks.current.onSelectWaypoint(picked.id.wpIndex as number)
        callbacks.current.onSelectSegment(null)
        return
      }
      if (picked?.id?.segIndex != null) {
        callbacks.current.onSelectSegment(picked.id.segIndex as number)
        callbacks.current.onSelectWaypoint(null)
        return
      }
      if (!callbacks.current.drawMode) {
        callbacks.current.onSelectWaypoint(null)
        callbacks.current.onSelectSegment(null)
        return
      }
      const cartesian = viewer.camera.pickEllipsoid(
        movement.position as never,
        viewer.scene.globe.ellipsoid,
      )
      if (!cartesian) return
      const carto = Cesium.Cartographic.fromCartesian(cartesian)
      callbacks.current.onAddWaypoint({
        lon: Cesium.Math.toDegrees(carto.longitude),
        lat: Cesium.Math.toDegrees(carto.latitude),
      })
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK)
    handlerRef.current = handler

    return () => {
      handler.destroy()
      viewer.destroy()
      viewerRef.current = null
      dsRef.current = null
    }
  }, [])

  useEffect(() => {
    const Cesium = window.Cesium
    const ds = dsRef.current
    const viewer = viewerRef.current
    if (!Cesium || !ds) return
    ds.entities.removeAll()
    if (waypoints.length === 0) return

    const maxHl = Math.max(1e-6, ...segments.map((s) => Math.abs(s.head_loss_m)))

    for (const [i, seg] of segments.entries()) {
      const a = waypoints[seg.from_index]
      const b = waypoints[seg.to_index]
      if (!a || !b) continue
      const t = Math.abs(seg.head_loss_m) / maxHl
      const color =
        selectedSegment === i
          ? Cesium.Color.YELLOW
          : Cesium.Color.fromCssColorString(heatColor(t))
      const lengthLabel =
        seg.length_m < 2000
          ? `${seg.length_m.toFixed(1)} m`
          : `${(seg.length_m / 1000).toFixed(2)} km`
      const hlDigits = seg.length_m < 2000 ? 3 : 2
      const entity = ds.entities.add({
        name: `Segment ${i + 1}`,
        description: `
          <b>Seg ${i + 1}</b> (WP${seg.from_index + 1}→WP${seg.to_index + 1})<br/>
          L=${lengthLabel}<br/>
          Δh=${seg.head_loss_m.toFixed(hlDigits)} m<br/>
          P=${seg.pressure_end_pa != null ? (seg.pressure_end_pa / 1e5).toFixed(2) : '—'} bar<br/>
          V=${seg.velocity_m_s.toFixed(2)} m/s · Re=${seg.reynolds.toExponential(2)}
        `,
        polyline: {
          positions: Cesium.Cartesian3.fromDegreesArray([a.lon, a.lat, b.lon, b.lat]),
          width: selectedSegment === i ? (scale === 'household' ? 10 : 8) : scale === 'household' ? 7 : 5,
          material: color,
          clampToGround: true,
        },
      })
      ;(entity as { segIndex?: number }).segIndex = i
    }

    if (segments.length === 0 && waypoints.length >= 2) {
      const flat = waypoints.flatMap((w) => [w.lon, w.lat])
      ds.entities.add({
        polyline: {
          positions: Cesium.Cartesian3.fromDegreesArray(flat),
          width: 4,
          material: Cesium.Color.fromCssColorString('#757575'),
          clampToGround: true,
        },
      })
    }

    for (const [i, w] of waypoints.entries()) {
      const selected = selectedIndex === i
      const entity = ds.entities.add({
        name: `WP${i + 1}`,
        description: `
          <b>Waypoint ${i + 1}</b><br/>
          Lon ${w.lon.toFixed(5)}, Lat ${w.lat.toFixed(5)}<br/>
          Elev ${w.elev_m != null ? w.elev_m.toFixed(1) + ' m' : '—'}
        `,
        position: Cesium.Cartesian3.fromDegrees(w.lon, w.lat),
        point: {
          pixelSize: selected ? 16 : 11,
          color: selected
            ? Cesium.Color.YELLOW
            : Cesium.Color.fromCssColorString('#6d28d9'),
          outlineColor: Cesium.Color.WHITE,
          outlineWidth: 2,
        },
        label: {
          text: `WP${i + 1}`,
          font: '12px sans-serif',
          fillColor: Cesium.Color.WHITE,
          outlineColor: Cesium.Color.BLACK,
          outlineWidth: 2,
          style: Cesium.LabelStyle.FILL_AND_OUTLINE,
          pixelOffset: new Cesium.Cartesian2(0, -16),
        },
      })
      ;(entity as { wpIndex?: number }).wpIndex = i
    }

    if (viewer && waypoints.length >= 1) {
      const pad =
        scale === 'household' ? 0.00025 : scale === 'distribution' ? 0.01 : 0.15
      const lons = waypoints.map((w) => w.lon)
      const lats = waypoints.map((w) => w.lat)
      const rect = Cesium.Rectangle.fromDegrees(
        Math.min(...lons) - pad,
        Math.min(...lats) - pad,
        Math.max(...lons) + pad,
        Math.max(...lats) + pad,
      )
      viewer.camera.flyTo({ destination: rect, duration: 0.6 })
    }
  }, [waypoints, segments, selectedIndex, selectedSegment, scale])

  return (
    <div className="globe-wrap">
      <div ref={containerRef} className="globe" />
      <div className="map-legend">
        <span>Head loss</span>
        <div className="legend-bar" />
        <span>low → high</span>
      </div>
      <div className="map-hint">
        {drawMode
          ? scale === 'household'
            ? 'Household mode — click to add short pipe runs (meter scale)'
            : 'Click map to add waypoints'
          : 'Click nodes/segments to inspect · toggle Draw to edit'}
      </div>
    </div>
  )
}

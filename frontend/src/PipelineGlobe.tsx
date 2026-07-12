import { useEffect, useRef } from 'react'
import type { GeoJSONFeatureCollection, TwinState } from './api'
import { bar } from './api'

declare global {
  interface Window {
    Cesium: typeof import('cesium')
  }
}

interface Props {
  twin: TwinState | null
  geojson: GeoJSONFeatureCollection | null
}

const STATUS_COLOR: Record<string, string> = {
  ok: '#64748b',
  warning: '#78716c',
  alarm: '#6d28d9',
  offline: '#94a3b8',
}

export function PipelineGlobe({ twin, geojson }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const viewerRef = useRef<InstanceType<typeof window.Cesium.Viewer> | null>(null)
  const dataSourceRef = useRef<InstanceType<typeof window.Cesium.CustomDataSource> | null>(null)

  useEffect(() => {
    if (!containerRef.current || viewerRef.current) return
    const Cesium = window.Cesium
    if (!Cesium) return

    // No Ion token — use OSM + Ellipsoid terrain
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

    // Dark industrial look
    viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString('#d7dbe0')
    viewer.scene.backgroundColor = Cesium.Color.fromCssColorString('#c5cad1')
    viewer.scene.fog.enabled = false
    viewer.scene.globe.enableLighting = false

    const ds = new Cesium.CustomDataSource('pipeline')
    viewer.dataSources.add(ds)
    dataSourceRef.current = ds
    viewerRef.current = viewer

    // Gulf Coast overview
    viewer.camera.setView({
      destination: Cesium.Cartesian3.fromDegrees(-94.55, 29.95, 180000),
    })

    return () => {
      viewer.destroy()
      viewerRef.current = null
      dataSourceRef.current = null
    }
  }, [])

  useEffect(() => {
    const Cesium = window.Cesium
    const ds = dataSourceRef.current
    const viewer = viewerRef.current
    if (!Cesium || !ds || !geojson) return

    ds.entities.removeAll()

    for (const f of geojson.features) {
      const props = f.properties
      const status = String(props.status ?? 'ok')
      const color = Cesium.Color.fromCssColorString(STATUS_COLOR[status] ?? STATUS_COLOR.ok)

      if (f.geometry.type === 'LineString') {
        const coords = f.geometry.coordinates as number[][]
        const positions = coords.flatMap(([lon, lat]) => [lon, lat])
        ds.entities.add({
          name: String(props.label),
          description: `
            <b>${props.label}</b><br/>
            Length: ${Number(props.length_m).toLocaleString()} m<br/>
            Diameter: ${props.diameter_m} m<br/>
            Flow: ${props.flow_m3s ?? '—'} m³/s<br/>
            Status: ${status}
          `,
          polyline: {
            positions: Cesium.Cartesian3.fromDegreesArray(positions),
            width: 5,
            material: color,
            clampToGround: true,
          },
        })
      }

      if (f.geometry.type === 'Point') {
        const [lon, lat] = f.geometry.coordinates as number[]
        const pressure = props.pressure_pa as number | null
        const sensorVal = props.sensor_value as number | null
        ds.entities.add({
          name: String(props.label),
          description: `
            <b>${props.label}</b> (${props.id})<br/>
            Pressure: ${bar(pressure ?? sensorVal)}<br/>
            Elevation: ${props.elevation_m} m<br/>
            Status: ${status}
          `,
          position: Cesium.Cartesian3.fromDegrees(lon, lat),
          point: {
            pixelSize: 14,
            color,
            outlineColor: Cesium.Color.WHITE,
            outlineWidth: 2,
            heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
          },
          label: {
            text: String(props.label),
            font: '13px Inter, sans-serif',
            fillColor: Cesium.Color.WHITE,
            outlineColor: Cesium.Color.BLACK,
            outlineWidth: 3,
            style: Cesium.LabelStyle.FILL_AND_OUTLINE,
            verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
            pixelOffset: new Cesium.Cartesian2(0, -16),
            heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
          },
        })
      }
    }

    if (viewer && twin?.network.junctions.length) {
      // keep current camera; first load already set
    }
  }, [geojson, twin])

  return <div ref={containerRef} className="globe" />
}

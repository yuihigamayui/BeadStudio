import {useEffect, useMemo, useRef, useState} from 'react';
import {Stage, Layer, Rect, Image as KImage} from 'react-konva';
import {GenerationControls, defaults} from './GenerationControls';
import {api, type ConversionSettings, type Version, type Strategy} from './api';

type Crop = [number, number, number, number];
type Point = [number, number];
type ChartPreview = {settings: ConversionSettings; png?: string; error?: string};
type AdjustmentView = 'preview' | 'saved' | 'crop';

export function SourceSettings({
  image, pattern, busy, onConvert,
}: {
  image: Version;
  pattern: Version;
  busy: boolean;
  onConvert: (settings: ConversionSettings) => void;
}) {
  const viewport = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [bitmap, setBitmap] = useState<HTMLImageElement>();
  const [brightness, setBrightness] = useState(1);
  const [contrast, setContrast] = useState(1);
  const [crop, setCrop] = useState<Crop>();
  const [start, setStart] = useState<Point>();
  const [strategy, setStrategy] = useState<Strategy>(() => ({...defaults, ...pattern.strategy}));
  const [size, setSize] = useState(pattern.matrix?.length || 48);
  const previousLimit = pattern.palette?.max_colors !== undefined ? pattern.palette.max_colors : pattern.strategy?.colors;
  const [colors, setColors] = useState(previousLimit ?? 12);
  const [unlimited, setUnlimited] = useState(previousLimit === null);
  const [preview, setPreview] = useState<ChartPreview>();
  const [view, setView] = useState<AdjustmentView>('preview');
  const pendingPreview = useRef<ConversionSettings | undefined>(undefined);

  useEffect(() => {
    if (view !== 'crop' || bitmap) return;
    const next = new Image();
    next.onload = () => setBitmap(next);
    next.src = '/api/images/' + image.id;
    return () => { next.onload = null; };
  }, [image.id, view, bitmap]);

  useEffect(() => {
    const element = viewport.current;
    if (!element) return;
    const resize = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)));
    resize.observe(element);
    return () => resize.disconnect();
  }, [view]);

  const limited = strategy.algorithm === 'V3' || !unlimited;
  const scale = bitmap && width ? Math.min(width / bitmap.width, 400 / bitmap.height, 1) : 1;
  const settings = useMemo<ConversionSettings>(() => {
    const adjustments = brightness !== 1 || contrast !== 1 || crop
      ? {brightness, contrast, crop} : undefined;
    return {...strategy, size, colors: limited ? colors : null, adjustments};
  }, [strategy, size, colors, limited, brightness, contrast, crop]);
  const valid = Number.isInteger(size) && size >= 10 && size <= 100 &&
    (!limited || (Number.isInteger(colors) && colors >= 2 && colors <= 32));

  useEffect(() => {
    pendingPreview.current = valid && !busy ? settings : undefined;
  }, [settings, valid, busy]);

  useEffect(() => {
    const request = new AbortController();
    let lastRequested: ConversionSettings | undefined;
    let updating = false;
    const interval = window.setInterval(async () => {
      const next = pendingPreview.current;
      if (!next || next === lastRequested || updating) return;
      lastRequested = next;
      updating = true;
      try {
        const result = await api<{png: string}>('/images/' + image.id + '/conversion-preview', next, request.signal);
        if (!request.signal.aborted) setPreview({settings: next, png: result.png});
      } catch (error) {
        if (!request.signal.aborted) {
          setPreview(previous => ({settings: next, png: previous?.png, error: (error as Error).message}));
        }
      } finally {
        updating = false;
      }
    }, 160);
    return () => {
      window.clearInterval(interval);
      request.abort();
    };
  }, [image.id]);

  const ready = valid && preview?.settings === settings && !!preview.png && !preview.error;
  const previewError = valid && preview?.settings === settings ? preview.error : undefined;
  const previewStatus = !valid ? '请填写有效的尺寸和色数。'
    : previewError || (ready ? size + ' × ' + size + ' 格 · 未保存' : '正在更新预览…');
  const columns = pattern.matrix?.[0]?.length;
  const rows = pattern.matrix?.length;

  return <form className="source-settings" aria-label="调整图纸"
    onChangeCapture={() => setView(current => current === 'saved' ? 'preview' : current)}
    onSubmit={event => {
      event.preventDefault();
      if (!busy && ready && view === 'preview') onConvert(settings);
    }}>
    <div className="spec-fields">
      <label>图纸边长（格）
        <input type="number" min={10} max={100} required value={size}
          onChange={event => setSize(+event.target.value)} />
      </label>
      <label>颜色上限
        <input type="number" min={2} max={32} required disabled={!limited} value={limited ? colors : ''}
          onChange={event => setColors(+event.target.value)} />
      </label>
      {strategy.algorithm !== 'V3' && <label className="inline-field">
        <input type="checkbox" checked={unlimited} onChange={event => setUnlimited(event.target.checked)} />不限色
      </label>}
      <label className="inline-field spec-zoom">图案大小 {Math.round(strategy.subject_scale * 100)}%
        <input type="range" min="0.5" max="2" step="0.05" value={strategy.subject_scale}
          onChange={event => setStrategy({...strategy, subject_scale: +event.target.value})} />
      </label>
    </div>
    <details className="source-advanced">
      <summary>更多调整</summary>
      <GenerationControls value={strategy} onChange={setStrategy} />
      <div className="toolbar source-tools">
        <label>亮度 {brightness.toFixed(2)}<input type="range" min="0" max="3" step="0.05" value={brightness}
          onChange={event => setBrightness(+event.target.value)} /></label>
        <label>对比度 {contrast.toFixed(2)}<input type="range" min="0" max="3" step="0.05" value={contrast}
          onChange={event => setContrast(+event.target.value)} /></label>
        <button type="button" disabled={view === 'crop' || busy} onClick={() => setView('crop')}>
          {crop ? '修改裁剪范围' : '裁剪底稿'}
        </button>
      </div>
    </details>
    {view === 'crop' ? <>
      <div className="spec-preview-bar">
        <p className="mode-note">拖框选择要保留的范围。</p>
        <div className="source-options">
          <button type="button" disabled={!crop || busy} onClick={() => setCrop(undefined)}>清除裁剪</button>
          <button type="button" onClick={() => {setStart(undefined); setView('preview');}}>完成裁剪</button>
        </div>
      </div>
      <div className="canvas spec-crop-workspace" aria-label="裁剪底稿">
        <div className="source-canvas-scroll" ref={viewport}>
          {bitmap && width > 0 &&
            <div className="canvas" style={{filter: `brightness(${brightness}) contrast(${contrast})`}}>
              <Stage width={bitmap.width * scale} height={bitmap.height * scale}
                onPointerDown={event => {
                  if (busy) return;
                  const point = event.target.getStage()?.getPointerPosition();
                  if (point) setStart([Math.round(point.x / scale), Math.round(point.y / scale)]);
                }}
                onPointerMove={event => {
                  const point = event.target.getStage()?.getPointerPosition();
                  if (start && point) {
                    const x = Math.max(0, Math.min(bitmap.width, Math.round(point.x / scale)));
                    const y = Math.max(0, Math.min(bitmap.height, Math.round(point.y / scale)));
                    if (x !== start[0] && y !== start[1]) {
                      setCrop([Math.min(start[0], x), Math.min(start[1], y), Math.max(start[0], x), Math.max(start[1], y)]);
                    }
                  }
                }}
                onPointerUp={() => setStart(undefined)} onPointerLeave={() => setStart(undefined)}
                onPointerCancel={() => setStart(undefined)}>
                <Layer>
                  <KImage image={bitmap} width={bitmap.width * scale} height={bitmap.height * scale} />
                  {crop && <Rect x={crop[0] * scale} y={crop[1] * scale}
                    width={(crop[2] - crop[0]) * scale} height={(crop[3] - crop[1]) * scale}
                    stroke="#5c4dd9" dash={[5, 3]} listening={false} />}
                </Layer>
              </Stage>
            </div>}
        </div>
      </div>
    </> : <>
      <div className="spec-preview-bar">
        <div className="source-options" aria-label="图纸对照">
          <button type="button" aria-pressed={view === 'preview'} onClick={() => setView('preview')}>调整后</button>
          <button type="button" aria-pressed={view === 'saved'} onClick={() => setView('saved')}>已保存图纸</button>
        </div>
        <p className={view === 'preview' && previewError ? 'warning' : 'mode-note'} role="status">
          {view === 'saved' ? columns + ' × ' + rows + ' 格' : previewStatus}
        </p>
      </div>
      <div className="canvas board-canvas spec-board-preview">
        {view === 'saved' ? <img src={'/api/patterns/' + pattern.id + '/export/png'} alt="已保存图纸" />
          : preview?.png && <img src={'data:image/png;base64,' + preview.png} alt="调整后的图纸" />}
      </div>
      <div className="spec-actions">
        <button type="submit" className="primary-button" disabled={busy || !ready || view !== 'preview'}>
          {busy ? '正在保存…' : '保存调整后的图纸'}
        </button>
      </div>
    </>}
  </form>;
}

export function sourceChoices(image: Version, versions: Version[]) {
  const ancestors = new Map(versions.map(version => [version.id, version]));
  const choices: {version: Version; label: string}[] = [];
  let current: Version | undefined = image;
  while (current) {
    if (current.role === 'blindbox') {
      choices.unshift({version: current, label: '盲盒预览'});
      break;
    }
    if (current.role === 'artwork') {
      if (!choices.length) choices.unshift({version: current, label: 'AI 底稿'});
    } else if (current.role === 'reference' || current.parent === null) {
      choices.unshift({version: current, label: '上传原图'});
      break;
    }
    current = current.parent ? ancestors.get(current.parent) : undefined;
  }
  if (!choices.some(choice => choice.version.id === image.id)) {
    choices.push({version: image, label: '当前底稿'});
  }
  return choices;
}

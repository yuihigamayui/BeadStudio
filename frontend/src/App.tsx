import {useEffect, useMemo, useRef, useState} from 'react';
import {api} from './api';
import type {Color, Review, Run, Version} from './api';
import {BeadCanvas} from './BeadCanvas';
import {BlindBox} from './BlindBox';
import {DesignFlow} from './DesignFlow';
import {SourceSettings, sourceChoices} from './SourceSettings';
import type {Matrix} from './selection';
import {assessDifficulty, inspectPattern} from './patternInsights';

type ArtworkRevision = {
  kind: 'edit' | 'redraw';
  before: Version;
  after: Version;
};

function artworkCheckMessage(check: Version['artwork_check']) {
  if (check?.status === 'checked') return check.issue || '未发现明显问题。';
  return '底稿检查暂不可用，请核对主体和背景。';
}

export function App() {
  const [page, setPage] = useState<'design' | 'blindbox' | 'review'>('design');
  const [palette, setPalette] = useState<Color[]>([]);
  const [image, setImage] = useState<Version>();
  const [pattern, setPattern] = useState<Version>();
  const [versions, setVersions] = useState<Version[]>([]);
  const [matrix, setMatrix] = useState<Matrix>([]);
  const [sourceChoice, setSourceChoice] = useState<string>();
  const [mobileView, setMobileView] = useState<'pattern' | 'source'>('pattern');
  const [busy, setBusy] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [editRequest, setEditRequest] = useState('');
  const [editProgress, setEditProgress] = useState('');
  const [editError, setEditError] = useState('');
  const [revision, setRevision] = useState<ArtworkRevision>();
  const [status, setStatus] = useState('');
  const [packSize, setPackSize] = useState(() => Number(localStorage.getItem('beadstudio.packSize') ?? 1000));
  const [packPrice, setPackPrice] = useState(() => Number(localStorage.getItem('beadstudio.packPrice') ?? 12));
  const [wastePercent, setWastePercent] = useState(() => Number(localStorage.getItem('beadstudio.wastePercent') ?? 10));
  const sourceAdjustments = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    localStorage.setItem('beadstudio.packSize', String(packSize));
    localStorage.setItem('beadstudio.packPrice', String(packPrice));
    localStorage.setItem('beadstudio.wastePercent', String(wastePercent));
  }, [packSize, packPrice, wastePercent]);

  async function refresh() {
    setVersions(await api<Version[]>('/projects'));
  }

  useEffect(() => {
    api<Version[]>('/projects').then(async saved => {
      setVersions(saved);
      const sample = saved.find(version => version.sample);
      const onlySample = sample && saved.every(version =>
        version.project === sample.project && (version.kind === 'image' || version.sample),
      );
      if (onlySample && !sessionStorage.getItem('beadstudio.run')) {
        await loadPattern(sample);
        setPage('review');
      }
    }).catch(error => setStatus(error.message));
  }, []);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setStatus('');
    try {
      await action();
      await refresh();
    } catch (error) {
      setStatus((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const dirty = !!pattern && JSON.stringify(pattern.matrix) !== JSON.stringify(matrix);
  const guard = () => !dirty || confirm('当前图纸有未保存修改，继续将丢弃修改。是否继续？');

  function applyPattern(version: Version) {
    setPattern(version);
    setMatrix(version.matrix || []);
  }

  async function loadPattern(version: Version) {
    const legacy = !['V3', 'flat', 'pindou', 'pindou_refine'].includes(version.strategy?.algorithm || '');
    const [colors, source] = await Promise.all([
      api<Color[]>('/palette?legacy=' + legacy),
      api<Version>('/versions/' + version.source),
    ]);
    setPalette(colors);
    setImage(source);
    setSourceChoice(undefined);
    setMobileView('pattern');
    applyPattern(version);
  }

  async function openReview(result: Review) {
    await loadPattern(await api<Version>('/versions/' + result.pattern_version_id));
    setPage('review');
    void refresh().catch(error => setStatus(error.message));
    window.scrollTo(0, 0);
  }

  function goToDesign() {
    if (page !== 'design' && !editProgress && !revision && guard()) {
      setPage('design');
      window.scrollTo(0, 0);
    }
  }

  function goToBlindBox() {
    if (page !== 'blindbox' && !editProgress && !revision && guard()) {
      setPage('blindbox');
      window.scrollTo(0, 0);
    }
  }

  async function openBlindBox(patternId: string) {
    await openReview({pattern_version_id: patternId, issues: []});
  }

  async function waitForArtwork(path: string, body: object, drawing: string) {
    let state = await api<Run>(path, body);
    while (state.status === 'queued' || state.status === 'running') {
      const stageLabels: Record<string, string> = {
        artwork_check: '正在检查重画底稿…',
        conversion: '正在重新转换图纸…',
      };
      setEditProgress(stageLabels[state.stage] || drawing);
      await new Promise(resolve => window.setTimeout(resolve, 1200));
      state = await api<Run>('/v1/runs/' + state.id);
    }
    if (state.status !== 'ready' || !state.pattern_version_id) {
      throw new Error(state.error?.message || '这次处理没有生成图纸。');
    }
    return api<Version>('/versions/' + state.pattern_version_id);
  }

  async function editArtwork() {
    const request = editRequest.trim();
    if (!pattern || !request || editProgress || revision || !guard()) return;
    setEditError('');
    setEditProgress('正在提交修改…');
    try {
      const path = '/v1/patterns/' + pattern.id + '/artwork-edits';
      const version = await waitForArtwork(path, {request}, 'AI 正在修改底稿…');
      await loadPattern(version);
      setSourceChoice(version.source);
      setRevision({kind: 'edit', before: pattern, after: version});
      setEditOpen(false);
      window.scrollTo(0, 0);
    } catch (error) {
      setEditError((error as Error).message);
    } finally {
      setEditProgress('');
    }
  }

  async function redrawArtwork() {
    if (!pattern || dirty || busy || editProgress || revision) return;
    setEditError('');
    setEditProgress('正在提交重画…');
    try {
      const next = await waitForArtwork('/v1/patterns/' + pattern.id + '/redraw', {}, 'GPT Image 正在按建议重画…');
      await loadPattern(next);
      setSourceChoice(next.source);
      setRevision({kind: 'redraw', before: pattern, after: next});
      setEditOpen(false);
      window.scrollTo(0, 0);
      await refresh();
    } catch (error) {
      setEditError((error as Error).message);
    } finally {
      setEditProgress('');
    }
  }

  async function showRevision(after: boolean) {
    if (!revision) return;
    const version = after ? revision.after : revision.before;
    await loadPattern(version);
    setSourceChoice(version.source);
  }

  async function finishRevision(accept: boolean) {
    if (!revision) return;
    if (accept) {
      const saved = await api<Version>('/v1/patterns/' + revision.after.id + '/accept-artwork-edit', {});
      await loadPattern(saved);
      setSourceChoice(saved.source);
      setEditRequest('');
    } else {
      await showRevision(false);
    }
    setRevision(undefined);
  }

  const counts = new Map<string, number>();
  for (const code of matrix.flat()) {
    if (code) counts.set(code, (counts.get(code) || 0) + 1);
  }
  const beadCount = Array.from(counts.values()).reduce((sum, n) => sum + n, 0);
  const cols = matrix[0]?.length || 0;
  const difficulty = pattern ? assessDifficulty(matrix) : undefined;
  const marginCells = pattern?.board?.margin_cells;
  const warnings = useMemo(() => inspectPattern(matrix, marginCells), [matrix, marginCells]);
  const artworkCheck = pattern?.artwork_check;
  const boardSize = Math.max(cols, matrix.length);
  const nextBoardSize = [29, 48, 58, 100].find(size => size > boardSize);
  const safePackSize = Math.max(1, packSize || 1);
  const safePackPrice = Math.max(0, packPrice || 0);
  const colorPurchases = [...counts].map(([code, count]) => {
    const reserved = Math.ceil(count * (1 + Math.max(0, wastePercent) / 100));
    const packs = Math.ceil(reserved / safePackSize);
    return {code, count, reserved, packs, beads: packs * safePackSize};
  });
  const packageCount = colorPurchases.reduce((sum, item) => sum + item.packs, 0);
  const purchaseBeads = colorPurchases.reduce((sum, item) => sum + item.beads, 0);
  const costEstimate = packageCount * safePackPrice;
  const patterns = versions.filter(version => version.kind === 'pattern' && !version.pending_artwork_edit);
  const redrawVersion = pattern && (pattern.redraw_of ? pattern :
    patterns.find(version => version.redraw_of === pattern.id && version.parent === pattern.id));
  const redrawOriginal = pattern?.redraw_of ? patterns.find(version => version.id === pattern.redraw_of) : pattern;
  const canRedraw = !!pattern?.run_id && !pattern.redraw_of && !redrawVersion &&
    artworkCheck?.status === 'checked' && !!artworkCheck.issue;
  const sample = patterns.find(version => version.sample);
  const choices = image ? sourceChoices(image, versions) : [];
  const compared = choices.find(choice => choice.version.id === sourceChoice) || choices[0];
  const canEditArtwork = !!pattern && image?.id === pattern.source && image?.role === 'artwork'
    && compared?.version.id === image.id && !revision;

  return <>
    <header className="workspace-header">
      <div className="header-content">
        <button type="button" className="wordmark" onClick={goToDesign} disabled={!!editProgress || !!revision}>
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /><i /><i /><i /><i /><i /></span>
          <span>Bead<span>Studio</span></span>
        </button>
        <nav className="workspace-nav" aria-label="工作台">
          <button aria-current={page === 'design' ? 'page' : undefined} onClick={goToDesign} disabled={!!editProgress || !!revision}>
            <span className="pixel-icon icon-plus" aria-hidden="true" />新建
          </button>
          <button aria-current={page === 'blindbox' ? 'page' : undefined} onClick={goToBlindBox} disabled={!!editProgress || !!revision}>
            <span className="pixel-icon icon-spark" aria-hidden="true" />盲盒
          </button>
          <button aria-current={page === 'review' ? 'page' : undefined} onClick={() => {
            setPage('review');
            window.scrollTo(0, 0);
          }}>
            <span className="pixel-icon icon-grid" aria-hidden="true" />审图
          </button>
        </nav>
        <span className="header-palette" title="MARD 221 社区色卡">
          <span aria-hidden="true"><i /><i /><i /></span>MARD 221
        </span>
      </div>
    </header>
    {page === 'design' ? <DesignFlow onReady={openReview} sample={sample} />
      : page === 'blindbox' ? <BlindBox onAccept={openBlindBox} />
      : <main className="review-main" data-mobile-view={mobileView}>
      <section className="version-browser pixel-panel" aria-label="图纸版本">
        <div className="version-browser-title"><h2>图纸版本</h2><small>选择版本继续查看或编辑</small></div>
        <div className="version-strip">
          {patterns.map(version => <button className={version.id === pattern?.id ? 'active' : ''}
            disabled={busy || !!editProgress || !!revision} key={version.id} onClick={() => {
              if (!guard()) return;
              setEditRequest('');
              setEditOpen(false);
              setEditError('');
              void run(async () => {
                await loadPattern(version);
              });
            }}>
            <span className="pixel-icon icon-grid" aria-hidden="true" />
            <span>{version.sample ? '动漫头像示例' : version.redraw_of ? '重画版' : (version.title || '拼豆图纸')}
              {!version.sample && <small>{version.id.slice(0, 7)}</small>}</span>
          </button>)}
          <button type="button" className="version-create" disabled={!!editProgress || !!revision}
            onClick={goToDesign}><span aria-hidden="true">＋</span><span>新建图纸</span></button>
          <button type="button" className="version-refresh text-button" disabled={busy}
            onClick={() => void refresh().catch(error => setStatus(error.message))}>刷新</button>
        </div>
      </section>
      {revision?.kind === 'edit' && <section className="revision-bar pixel-panel" aria-label="AI 修改前后对照">
        <div className="source-options">
          <button type="button" disabled={busy} aria-pressed={pattern?.id === revision.before.id}
            onClick={() => void run(() => showRevision(false))}>修改前</button>
          <button type="button" disabled={busy} aria-pressed={pattern?.id === revision.after.id}
            onClick={() => void run(() => showRevision(true))}>修改后</button>
        </div>
        <div className="revision-actions">
          <button type="button" disabled={busy} onClick={() => void run(() => finishRevision(false))}>保留原版</button>
          <button type="button" className="primary-button" disabled={busy}
            onClick={() => void run(() => finishRevision(true))}>保存修改版</button>
        </div>
      </section>}
      {revision?.kind === 'redraw' && <section className="redraw-comparison pixel-panel" aria-label="重画前后对照">
        <div className="redraw-comparison-header">
          <div><h2>重画对照</h2><p>两个版本已保存。点选图纸，在下方画布放大检查。</p></div>
          <button type="button" disabled={busy} onClick={() => setRevision(undefined)}>退出对比</button>
        </div>
        <div className="redraw-comparison-grid">
          {[revision.before, revision.after].map((version, index) =>
            <button type="button" className="redraw-card" key={version.id} disabled={busy}
              aria-pressed={pattern?.id === version.id}
              onClick={() => void run(() => showRevision(index === 1))}>
              <strong>{index === 0 ? '原版' : '重画版'}</strong>
              <img src={'/api/patterns/' + version.id + '/export/png'} alt="" />
              <small>{artworkCheckMessage(version.artwork_check)}</small>
            </button>)}
        </div>
      </section>}
      {!!editProgress && <p className="mode-note artwork-edit-status" role="status">{editProgress}</p>}
      {editError && <p className="warning" role="alert">{editError}</p>}
      {image && pattern && <div className="mobile-review-switch" aria-label="审图视图">
        <button type="button" aria-pressed={mobileView === 'pattern'} onClick={() => setMobileView('pattern')}>拼豆图纸</button>
        <button type="button" aria-pressed={mobileView === 'source'} onClick={() => setMobileView('source')}>对照图片</button>
      </div>}
      <div className="review-layout">
        <div className={`review-workspace${image ? ' has-comparison' : ''}`}>
          <div className="review-left-stack">
          {pattern && difficulty && <section className="pixel-panel difficulty-panel">
            <div className="panel-heading"><h2>制作难度评估</h2><span className={`difficulty-badge difficulty-${difficulty.level}`}>{difficulty.level}</span></div>
            <div className="panel-content">
              <div className="difficulty-facts">
                <span><b>{difficulty.colorCount}</b> 种颜色</span>
                <span><b>{(difficulty.transitionRate * 100).toFixed(0)}%</b> 相邻色变化</span>
              </div>
              <div className="difficulty-advice">
                <div><strong>难度适配建议</strong>
                  <p>{nextBoardSize && ['进阶', '高阶'].includes(difficulty.level)
                    ? `当前为 ${boardSize} × ${boardSize} 格，局部换色较多。若优先保证清晰度，可考虑增至 ${nextBoardSize} × ${nextBoardSize} 格。`
                    : boardSize >= 100
                      ? '当前图纸已使用最大尺寸；清晰度还可以通过调整原图和转换方式改善。'
                      : '当前图纸可按现有尺寸制作；如果更看重清晰度，也可以尝试增大图纸尺寸。'}</p>
                </div>
                {image && nextBoardSize && <button type="button" disabled={busy || !!editProgress || !!revision} onClick={() => {
                  if (sourceAdjustments.current) {
                    sourceAdjustments.current.open = true;
                    sourceAdjustments.current.scrollIntoView({behavior: 'smooth', block: 'center'});
                  }
                }}>调整尺寸</button>}
              </div>
            </div>
          </section>}
          {image && compared && <section className="pixel-panel review-source" aria-label="来源对照">
            <div className="panel-heading"><h2>来源对照</h2></div>
            <div className="panel-content">
              <div className="source-options" aria-label="对照图片">
                {choices.map(choice => <button key={choice.version.id} type="button"
                  aria-pressed={choice.version.id === compared.version.id}
                  onClick={() => setSourceChoice(choice.version.id)}>{choice.label}</button>)}
              </div>
              <div className="canvas source-comparison">
                <img src={'/api/images/' + compared.version.id} alt={compared.label} />
              </div>
              {pattern && pattern.project !== image.project &&
                <p className="warning">这张来源图属于另一个项目。</p>}
              {canEditArtwork && <div className="artwork-edit">
                <button type="button" className="primary-button" disabled={busy || !!editProgress}
                  aria-expanded={editOpen}
                  onClick={() => {setEditOpen(!editOpen); setEditError('');}}>用 AI 修改</button>
                {editOpen && <form onSubmit={event => {event.preventDefault(); void editArtwork();}}>
                  <label className="stacked-field">想改哪里？
                    <textarea rows={3} maxLength={2000} value={editRequest} disabled={busy || !!editProgress}
                      placeholder="例如：把刘海高光合成两块，保持眼睛和马尾原样。"
                      onChange={event => setEditRequest(event.target.value)} />
                  </label>
                  <button type="submit" disabled={!editRequest.trim() || busy || !!editProgress}>修改并重转</button>
                </form>}
              </div>}
              <details ref={sourceAdjustments} className="source-adjustments" hidden={!!editProgress || !!revision}>
                <summary>调整与重转</summary>
                <SourceSettings key={image.id} image={image} pattern={pattern} busy={busy}
                  onEdit={settings => void run(async () => {
                    const edited = await api<Version>('/images/' + image.id + '/edit', settings);
                    setImage(edited);
                    setSourceChoice(edited.id);
                  })}
                  onConvert={settings => {
                    if (!guard()) return;
                    void run(async () => {
                      const version = await api<Version>('/images/' + image.id + '/convert', settings);
                      await loadPattern(version);
                    });
                  }} />
              </details>
            </div>
          </section>}
          </div>
          <section className="review-pattern pixel-panel">
            <div className="panel-heading review-heading">
              <h2>拼豆画布</h2>
            </div>
            <div className="panel-content">
              {status && <p className="warning" role="alert">{status}</p>}
              {busy && <p role="status">处理中…</p>}
              {artworkCheck && !revision && <div className="artwork-check-card">
                <div><strong>底稿检查</strong><p>{artworkCheckMessage(artworkCheck)}</p></div>
                {canRedraw && <button className="primary-button redraw-button" type="button"
                  disabled={dirty || busy || !!editProgress} onClick={() => void redrawArtwork()}>
                  {editProgress ? '正在处理…' : '按建议重画一次'}
                </button>}
                {redrawOriginal && redrawVersion && <button className="redraw-button" type="button"
                  disabled={dirty || busy || !!editProgress}
                  onClick={() => setRevision({kind: 'redraw', before: redrawOriginal, after: redrawVersion})}>
                  查看重画对照
                </button>}
                {(canRedraw || redrawVersion) && dirty && <small>请先保存画布修改。</small>}
              </div>}
              {warnings.multipleComponents &&
                <p className="warning">图案有分离部分，请确认是否需要单独制作。</p>}
              {warnings.insufficientMargin &&
                <p className="warning">部分边距偏小，请在导出前检查边缘。</p>}
              {pattern ? <div inert={!!editProgress || !!revision}>
                <BeadCanvas matrix={matrix} palette={palette} onChange={setMatrix} resetKey={pattern.id} />
              </div>
                : <div className="review-empty">
                  <span className="pixel-icon icon-grid" aria-hidden="true" />
                  <p>选择一个已有图纸，或先新建一张。</p>
                  <button className="primary-button" onClick={goToDesign}>新建图纸 →</button>
                </div>}
            </div>
          </section>
        </div>
        <aside className="review-sidebar">
          {pattern && <section className="pixel-panel review-materials">
            <div className="panel-heading"><h2>材料统计</h2></div>
            <div className="panel-content">
              <div className="materials-summary"><strong>{counts.size} <small>色</small></strong>
                <strong>{beadCount} <small>颗</small></strong></div>
              <div className="materials">
                {colorPurchases.sort((a, b) => b.count - a.count).map(item =>
                  <span key={item.code} title={`需 ${item.reserved} 颗，按整包采购约 ${item.packs} 包`}>
                    <i style={{background: palette.find(color => color.id === item.code)?.hex}} />{item.code}
                    <b>{item.count}</b><small>{item.packs}包</small>
                  </span>)}
              </div>
              <section className="cost-estimate" aria-label="制作成本估算">
                <div className="cost-heading"><strong>耗材成本估算</strong><span>可按实际包装调整</span></div>
                <div className="cost-fields">
                  <label>每包豆数<input type="number" min={1} max={100000} value={packSize}
                    onChange={event => setPackSize(Math.max(1, Number(event.target.value) || 1))} /></label>
                  <label>每包价格<input type="number" min={0} step={0.1} value={packPrice}
                    onChange={event => setPackPrice(Math.max(0, Number(event.target.value) || 0))} /></label>
                  <label>损耗预留<select value={wastePercent} onChange={event => setWastePercent(Number(event.target.value))}>
                    {[0, 5, 10, 15, 20].map(value => <option key={value} value={value}>{value}%</option>)}
                  </select></label>
                </div>
                <div className="cost-totals">
                  <div><span>预计材料费</span><strong>¥{costEstimate.toFixed(2)}</strong></div>
                  <div><span>需购买</span><strong>{packageCount}<small> 包</small></strong></div>
                  <div><span>采购豆数</span><strong>{purchaseBeads.toLocaleString()}<small> 颗</small></strong></div>
                </div>
                <p>按每种颜色分别整包购买，已预留 {wastePercent}% 损耗。</p>
              </section>
              <button className="primary-button save-button" disabled={busy || !dirty || !!editProgress || !!revision}
                onClick={() => void run(async () => {
                  setPattern(await api<Version>('/patterns/' + pattern.id + '/save', {matrix}));
                })}>保存为新版本</button>
              {pattern.pending_artwork_edit ? <p className="mode-note">保存修改版后即可导出。</p>
                : dirty ? <p className="mode-note">保存修改后即可导出。</p>
                : <div className="exports">
                  {([['numbered', '编号图纸 PNG'], ['png', '像素 PNG'], ['materials', '材料清单 CSV']]).map(([format, name]) =>
                    <a key={format} download={format === 'materials' ? 'bead-materials.csv' : 'bead-' + format + '.png'}
                      href={'/api/patterns/' + pattern.id + '/export/' + format}>{name}<span aria-hidden="true">↓</span></a>)}
                </div>}
            </div>
          </section>}
        </aside>
      </div>
    </main>}
  </>;
}

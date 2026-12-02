import {useEffect, useRef, useState} from 'react';
import {api} from './api';
import type {BlindBoxCatalog, BlindBoxDraw} from './api';

const HISTORY = 6;

export function BlindBox({onAccept}: {onAccept: (patternId: string) => Promise<void>}) {
  const [catalog, setCatalog] = useState<BlindBoxCatalog>();
  const [picked, setPicked] = useState<string[]>([]);
  const [size, setSize] = useState(48);
  const [colors, setColors] = useState(16);
  const [style, setStyle] = useState('classic');
  const [complexity, setComplexity] = useState(2);
  const [draw, setDraw] = useState<BlindBoxDraw>();
  const [history, setHistory] = useState<BlindBoxDraw[]>([]);
  const [count, setCount] = useState(0);
  const [busy, setBusy] = useState(false);
  const [accepting, setAccepting] = useState(false);
  const [error, setError] = useState('');
  const stage = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api<BlindBoxCatalog>('/v1/blindbox/catalog')
      .then(value => {
        setCatalog(value);
        setSize(value.defaults.size);
        setColors(value.defaults.colors);
        setStyle(value.defaults.style);
        setComplexity(value.defaults.complexity);
      })
      .catch(cause => setError((cause as Error).message));
  }, []);

  async function roll() {
    if (busy || accepting) return;
    setBusy(true);
    setError('');
    try {
      const exclude = history.map(item => item.signature).slice(-20);
      const next = await api<BlindBoxDraw>('/v1/blindbox/draws', {
        categories: picked, size, colors, exclude, style, complexity,
      });
      setDraw(next);
      setHistory(items => [...items, next].slice(-HISTORY));
      setCount(value => value + 1);
      window.setTimeout(() => stage.current?.scrollIntoView({behavior: 'smooth', block: 'center'}), 30);
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function accept() {
    if (!draw || accepting) return;
    setAccepting(true);
    setError('');
    try {
      const result = await api<{pattern_version_id: string}>(
        `/v1/blindbox/draws/${draw.id}/accept`, {});
      await onAccept(result.pattern_version_id);
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setAccepting(false);
    }
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.code !== 'Space' || document.activeElement !== document.body) return;
      event.preventDefault();
      void roll();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  function toggle(key: string) {
    setPicked(current => current.includes(key) ? current.filter(item => item !== key) : [...current, key]);
  }

  const categories = catalog?.categories || [];
  const label = picked.length ? picked.map(key => categories.find(item => item.key === key)?.label).join('、') : '全都要';

  return <main className="design-main blindbox-main">
    <div className="page-heading">
      <h1>盲盒<span aria-hidden="true" className="heading-period">.</span></h1>
      <p>不用想拼什么，选个大概方向，抽到你满意为止。</p>
    </div>

    <section className="pixel-panel blindbox-controls" aria-label="盲盒设置">
      <div className="field-label">想要哪一类<small>不选就是全都要</small></div>
      <div className="chip-row" role="group" aria-label="分类">
        {categories.map(item => <button type="button" key={item.key}
          aria-pressed={picked.includes(item.key)}
          disabled={busy || accepting}
          onClick={() => toggle(item.key)}>{item.label}</button>)}
      </div>

      <div className="field-label">什么风格<small>同一题材换个味道</small></div>
      <div className="chip-row" role="group" aria-label="风格">
        {(catalog?.styles || []).map(item => <button type="button" key={item.key}
          aria-pressed={style === item.key}
          disabled={busy || accepting}
          onClick={() => setStyle(item.key)}>{item.label}</button>)}
      </div>

      <div className="blindbox-options">
        <label className="inline-field">方板边长
          <select value={size} disabled={busy || accepting}
            onChange={event => setSize(+event.target.value)}>
            {(catalog?.sizes || [29, 48, 58, 100]).map(value =>
              <option key={value} value={value}>{value} × {value}</option>)}
          </select>
        </label>
        <label className="inline-field">色数上限
          <select value={colors} disabled={busy || accepting}
            onChange={event => setColors(+event.target.value)}>
            {[8, 12, 16, 24].map(value => <option key={value} value={value}>{value} 色</option>)}
          </select>
        </label>
        <div className="segmented" role="group" aria-label="复杂度">
          {(catalog?.complexities || [
            {value: 1, label: '简单', colors: 6},
            {value: 2, label: '标准', colors: 10},
            {value: 3, label: '复杂', colors: 16},
          ]).map(item => <button type="button" key={item.value}
            aria-pressed={complexity === item.value}
            disabled={busy || accepting}
            onClick={() => setComplexity(item.value)}>{item.label}</button>)}
        </div>
        <button type="button" className="primary-button blindbox-open"
          disabled={busy || accepting} onClick={() => void roll()}>
          {busy ? '正在抽…' : draw ? '再抽一个' : '开盲盒'}
          <span aria-hidden="true">→</span>
        </button>
        <span className="blindbox-count" role="status">
          {count ? `已经抽了 ${count} 个` : '本盒：' + label}
        </span>
      </div>
      {error && <p className="warning" role="alert">{error}</p>}
    </section>

    <div ref={stage}>
      {draw
        ? <section className="pixel-panel blindbox-card" aria-live="polite">
          <div className="blindbox-stage" key={draw.id}>
            <img src={draw.preview_url} alt={`${draw.title} 的拼豆图纸预览`} />
          </div>
          <div className="blindbox-info">
            <span className="blindbox-tag">{draw.category_label}</span>
            <h2>{draw.title}</h2>
            <p className="blindbox-stats">
              {draw.size} × {draw.size} 格 · {draw.stats.colors} 色 · {draw.stats.beads} 颗
              <br />
              {draw.style_label} · {draw.complexity_label}
              {draw.provider === 'gallery' && <small> · 来自精选图库</small>}
            </p>
            <div className="blindbox-swatches" aria-label="用到的色号">
              {draw.palette.map(entry => <i key={entry.id} title={`${entry.id} ${entry.name}`}
                style={{background: entry.hex}} />)}
            </div>
            <div className="blindbox-actions">
              <button type="button" disabled={busy || accepting} onClick={() => void roll()}>
                {busy ? '正在抽…' : '换一个'}
              </button>
              <button type="button" className="primary-button" disabled={busy || accepting}
                onClick={() => void accept()}>
                {accepting ? '正在打开…' : '就它了，去编辑'}
              </button>
            </div>
            <p className="mode-note">「换一个」不会重复抽到刚才这些；空格键也可以。</p>
          </div>
        </section>
        : <section className="pixel-panel blindbox-empty">
          <span aria-hidden="true" className="pixel-icon icon-spark" />
          <p>按「开盲盒」，这里会出现一张随机的拼豆图纸。</p>
          <small>抽到喜欢的可以直接编辑、保存和导出材料清单。</small>
        </section>}
    </div>

    {history.length > 1 && <section className="blindbox-history" aria-label="刚才抽到的">
      <span>刚才抽到的</span>
      {history.slice(0, -1).reverse().map(item =>
        <button type="button" key={item.id} disabled={busy || accepting}
          onClick={() => setDraw(item)} title={item.title}>
          <img src={item.preview_url} alt={item.title} loading="lazy" />
        </button>)}
    </section>}
  </main>;
}

import { useCallback, useEffect, useMemo, useState } from 'react'

const NAV_ITEMS = [
  { id: 'overview', label: 'Market overview', icon: 'grid' },
  { id: 'research', label: 'Stock research', icon: 'chart' },
]

async function api(url) {
  const response = await fetch(url, { headers: { Accept: 'application/json' } })
  let data
  try {
    data = await response.json()
  } catch {
    data = {}
  }
  if (!response.ok) throw new Error(data.detail || data.message || `Request failed (${response.status})`)
  return data
}

function flatten(data) {
  if (Array.isArray(data)) return data
  if (data && typeof data === 'object') return Object.values(data).flatMap(flatten)
  return []
}

function number(value, digits = 2) {
  if (value === null || value === undefined || value === '') return '—'
  const parsed = Number(value)
  return Number.isFinite(parsed)
    ? parsed.toLocaleString('en-IN', { maximumFractionDigits: digits })
    : String(value)
}

function currency(value) {
  return value === null || value === undefined || value === '' ? '—' : `₹${number(value)}`
}

function date(value, options = { day: '2-digit', month: 'short', year: 'numeric' }) {
  if (!value) return 'Timestamp unavailable'
  const parsed = new Date(value)
  return Number.isNaN(parsed.getTime()) ? String(value) : parsed.toLocaleString('en-IN', options)
}

function Icon({ name, size = 18 }) {
  const common = { width: size, height: size, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.7, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true }
  const paths = {
    grid: <><rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/></>,
    chart: <><path d="M4 19.5h16"/><path d="m5 15 4-4 3 2 6-7"/><path d="M15 6h3v3"/></>,
    search: <><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5"/></>,
    arrow: <><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></>,
    chevron: <path d="m9 18 6-6-6-6"/>,
    pulse: <><path d="M3 12h4l3-7 4 14 3-7h4"/></>,
    clock: <><circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/></>,
    menu: <><path d="M4 7h16M4 12h16M4 17h16"/></>,
    close: <><path d="m6 6 12 12M18 6 6 18"/></>,
    alert: <><path d="M12 8v4m0 4h.01"/><path d="M10.3 3.9 2.8 17a2 2 0 0 0 1.7 3h15a2 2 0 0 0 1.7-3l-7.5-13.1a2 2 0 0 0-3.4 0Z"/></>,
  }
  return <svg {...common}>{paths[name] || paths.grid}</svg>
}

function Brand() {
  return <div className="brand-lockup"><div className="brand-mark"><span /></div><div><strong>Northstar</strong><small>MARKET RESEARCH</small></div></div>
}

function Sidebar({ page, onNavigate, open, onClose }) {
  return <>
    {open && <button className="sidebar-scrim" aria-label="Close navigation" onClick={onClose} />}
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <div className="sidebar-top"><Brand /><button className="icon-button sidebar-close" onClick={onClose} aria-label="Close navigation"><Icon name="close" /></button></div>
      <div className="workspace-label">WORKSPACE</div>
      <nav aria-label="Main navigation">
        {NAV_ITEMS.map(item => <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`} onClick={() => { onNavigate(item.id); onClose() }}>
          <Icon name={item.icon} /><span>{item.label}</span>{item.id === 'research' && <Icon name="chevron" size={15} />}
        </button>)}
      </nav>
      <div className="sidebar-bottom"><span className="live-dot" />NSE data connection <span className="connection-label">API</span></div>
    </aside>
  </>
}

function Topbar({ page, symbol, onMenu }) {
  return <header className="topbar"><button className="icon-button menu-button" onClick={onMenu} aria-label="Open navigation"><Icon name="menu" /></button>
    <div className="breadcrumbs"><span>Workspace</span><span className="crumb-divider">/</span><strong>{page === 'research' ? symbol || 'Stock research' : 'Market overview'}</strong></div>
    <div className="topbar-right"><span className="market-pill"><span className="live-dot" /> NSE MARKET</span><span className="topbar-date">{new Date().toLocaleDateString('en-IN', { weekday: 'short', day: '2-digit', month: 'short' })}</span></div>
  </header>
}

function PageHeading({ eyebrow, title, subtitle, right }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>{right}</div>
}

function StateMessage({ type = 'empty', title, detail, action }) {
  return <div className={`state-message state-${type}`}><div className="state-icon"><Icon name={type === 'error' ? 'alert' : type === 'loading' ? 'pulse' : 'chart'} /></div><div><strong>{title}</strong>{detail && <p>{detail}</p>}{action}</div></div>
}

function SearchBox({ value, onChange, onSubmit, loading = false, compact = false }) {
  return <form className={`search-box ${compact ? 'search-compact' : ''}`} onSubmit={event => { event.preventDefault(); onSubmit() }}>
    <Icon name="search" size={19} /><input aria-label="NSE stock symbol" value={value} onChange={event => onChange(event.target.value.toUpperCase())} placeholder="Search a stock symbol, e.g. RELIANCE" />
    <span className="search-hint">NSE</span><button disabled={loading || !value.trim()}>{loading ? 'Loading…' : 'Research'}<Icon name="arrow" size={16} /></button>
  </form>
}

function IndexCard({ item }) {
  const change = Number(item.change)
  const positive = Number.isFinite(change) && change >= 0
  return <article className="index-card"><div className="index-card-top"><span className="index-symbol"><Icon name="pulse" size={16} /></span><span className="index-period">LIVE SNAPSHOT</span></div>
    <div className="index-name">{item.indexName || 'Index'}</div><div className="index-value">{number(item.last)}</div>
    <div className={`index-change ${positive ? 'positive' : 'negative'}`}><span className="change-arrow">{positive ? '↗' : '↘'}</span>{number(item.change)} <span>({number(item.percChange)}%)</span></div>
    <div className="index-time">As of {item.timeVal || 'time unavailable'}</div>
  </article>
}

function GainersTable({ data, loading, error, onSelect }) {
  if (loading) return <StateMessage type="loading" title="Loading market movers" detail="Fetching the latest available NSE snapshot." />
  if (error) return <StateMessage type="error" title="Gainers unavailable" detail={error} />
  if (!data.length) return <StateMessage title="No gainers returned" detail="The market data service returned no rows for this snapshot." />
  return <div className="table-scroll"><table className="data-table"><thead><tr><th>Company / symbol</th><th>Last price</th><th>Change</th><th>Change %</th><th /></tr></thead><tbody>{data.slice(0, 8).map((stock, index) => {
    const symbol = stock.symbol || stock.symbolName || stock.name || '—'
    const researchSymbol = stock.symbol || stock.symbolName || ''
    const changePercent = stock.percChange ?? stock.pChange
    const positive = Number(changePercent) >= 0
    return <tr key={`${symbol}-${index}`}><td><button className="stock-link" disabled={!researchSymbol} onClick={() => onSelect(researchSymbol)}><span className="ticker-avatar">{String(symbol).slice(0, 1)}</span><span><strong>{symbol}</strong><small>NSE · Equity</small></span></button></td><td>{currency(stock.ltp ?? stock.lastPrice ?? stock.lastTradedPrice)}</td><td className={positive ? 'positive' : 'negative'}>{number(stock.change)}</td><td><span className={`percent-chip ${positive ? 'positive-chip' : 'negative-chip'}`}>{positive ? '+' : ''}{number(changePercent)}%</span></td><td><button className="row-arrow" disabled={!researchSymbol} aria-label={`Research ${symbol}`} onClick={() => onSelect(researchSymbol)}><Icon name="arrow" size={16} /></button></td></tr>
  })}</tbody></table></div>
}

function BreadthCard({ data, loading, error }) {
  if (loading) return <div className="breadth-content"><div className="skeleton-line" /><div className="skeleton-line short" /></div>
  if (error) return <StateMessage type="error" title="Breadth unavailable" detail={error} />
  if (!data || !Object.keys(data).length) return <StateMessage title="No breadth data" detail="The market data service has no breadth snapshot right now." />
  const values = [['Advances', data.advances, 'positive'], ['Declines', data.declines, 'negative'], ['Unchanged', data.unchanged, 'neutral']]
  const total = Number(data.total_stocks)
  return <div className="breadth-content"><div className="breadth-total"><strong>{number(data.total_stocks, 0)}</strong><span>stocks tracked</span></div><div className="breadth-bar" aria-label="Market breadth composition">{values.map(([label, value, className]) => <span key={label} className={`breadth-segment ${className}`} style={{ width: `${total > 0 ? Math.max(0, Number(value) / total * 100) : 0}%` }} />)}</div><div className="breadth-legend">{values.map(([label, value, className]) => <div key={label}><span className={`legend-dot ${className}`} /><span>{label}</span><strong>{number(value, 0)}</strong></div>)}</div><div className="breadth-date">Reported {data.date || 'date unavailable'}</div></div>
}

function OverviewPage({ indices, indicesState, gainers, gainersState, breadth, breadthState, query, setQuery, onSearch, searching, onSelect }) {
  const indexItems = useMemo(() => {
    const all = flatten(indices)
    const preferred = ['NIFTY 50', 'NIFTY BANK', 'NIFTY IT', 'NIFTY NEXT 50', 'NIFTY MIDCAP 100', 'NIFTY FINANCIAL SERVICES']
    const selected = preferred.map(name => all.find(item => item.indexName === name)).filter(Boolean)
    return selected.length ? selected : all.slice(0, 6)
  }, [indices])
  return <>
    <PageHeading eyebrow="MARKET INTELLIGENCE" title="Market overview" subtitle="A clear view of the latest available NSE market data." right={<div className="snapshot-badge"><span className="live-dot" />Data snapshot</div>} />
    <section className="research-banner"><div className="banner-copy"><span className="banner-kicker">COMPANY RESEARCH</span><h2>Find your next research angle.</h2><p>Look up an NSE listed stock and explore its quote and stored price history.</p></div><SearchBox value={query} onChange={setQuery} onSubmit={onSearch} loading={searching} /></section>
    <section className="content-section"><div className="section-heading"><div><div className="eyebrow">MARKET PULSE</div><h2>Major indices</h2></div><span className="section-meta">Latest available values</span></div>
      {indicesState.loading ? <div className="index-grid">{Array.from({ length: 4 }, (_, i) => <div className="index-card skeleton-card" key={i}><div className="skeleton-line" /><div className="skeleton-line wide" /><div className="skeleton-line short" /></div>)}</div> : indicesState.error ? <StateMessage type="error" title="Index data unavailable" detail={indicesState.error} /> : indexItems.length ? <div className="index-grid">{indexItems.map((item, index) => <IndexCard item={item} key={item.indexName || index} />)}</div> : <StateMessage title="No index data returned" detail="The NSE market service did not return index values." />}
    </section>
    <div className="overview-lower"><section className="content-section movers-section"><div className="section-heading"><div><div className="eyebrow">TODAY’S ACTIVITY</div><h2>Top gainers</h2></div><span className="section-meta">NSE snapshot</span></div><GainersTable data={gainers} loading={gainersState.loading} error={gainersState.error} onSelect={onSelect} /></section>
      <section className="content-section breadth-section"><div className="section-heading"><div><div className="eyebrow">MARKET PARTICIPATION</div><h2>Market breadth</h2></div><Icon name="pulse" /></div><BreadthCard data={breadth} loading={breadthState.loading} error={breadthState.error} /></section></div>
    <footer className="page-footnote"><span><Icon name="clock" size={15} />Values reflect timestamps returned by the NSE data service.</span><span>For research and informational use</span></footer>
  </>
}

function PriceChart({ observations }) {
  const points = observations
    .map(item => item.last_traded_price)
    .filter(value => value !== null && value !== undefined && value !== '')
    .map(Number)
    .filter(Number.isFinite)
  if (!points.length) return <StateMessage title="No chartable prices" detail="Stored observations have no usable last traded price." />
  const width = 760
  const height = 220
  const pad = { x: 8, y: 16 }
  const min = Math.min(...points)
  const max = Math.max(...points)
  const range = max - min || Math.abs(max) * 0.01 || 1
  const coords = points.map((point, index) => `${pad.x + (points.length === 1 ? (width - pad.x * 2) / 2 : index / (points.length - 1) * (width - pad.x * 2))},${height - pad.y - ((point - min) / range) * (height - pad.y * 2)}`).join(' ')
  const first = points[0]
  const last = points[points.length - 1]
  const positive = last >= first
  return <div className="chart-wrap"><div className="chart-summary"><div><span>FIRST OBSERVED</span><strong>{currency(first)}</strong></div><div><span>LATEST OBSERVED</span><strong>{currency(last)}</strong></div><div className={positive ? 'positive' : 'negative'}><span>OBSERVED CHANGE</span><strong>{first ? `${positive ? '+' : ''}${number((last - first) / first * 100)}%` : '—'}</strong></div></div><svg className="price-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Historical stored prices"><defs><linearGradient id="chart-fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#72d7b0" stopOpacity=".2"/><stop offset="100%" stopColor="#72d7b0" stopOpacity="0"/></linearGradient></defs><path d={`M ${coords.replaceAll(' ', ' L ')} L ${width - pad.x},${height} L ${pad.x},${height} Z`} fill="url(#chart-fill)"/><polyline points={coords} fill="none" stroke={positive ? '#68d5ae' : '#f18484'} strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke" />{points.length === 1 && <circle cx={width / 2} cy={height / 2} r="4" fill="#68d5ae" />}</svg><div className="chart-axis"><span>{date(observations[0]?.market_timestamp || observations[0]?.retrieved_at)}</span><span>{date(observations.at(-1)?.market_timestamp || observations.at(-1)?.retrieved_at)}</span></div></div>
}

function Metric({ label, value, prefix = '' }) {
  return <div className="detail-metric"><span>{label}</span><strong>{prefix}{value}</strong></div>
}

function StockDetailPage({ symbol, query, setQuery, onSearch, searching, quote, quoteState, history, historyState }) {
  const stock = quote?.stock || quote || {}
  const summary = history?.summary || {}
  const observations = history?.observations || []
  const quoteAvailable = !quoteState.loading && !quoteState.error && quote
  const company = stock.companyName || stock.company_name || summary.company_name
  const changePositive = Number(stock.change) >= 0
  return <>
    <PageHeading eyebrow="EQUITY RESEARCH" title={symbol || 'Stock research'} subtitle="Company quote and locally stored market observations." right={<span className="symbol-chip">NSE · EQ</span>} />
    <div className="detail-search-row"><SearchBox value={query} onChange={setQuery} onSubmit={onSearch} loading={searching} compact /></div>
    {!symbol ? <section className="content-section"><StateMessage title="Choose a stock to research" detail="Enter an NSE symbol above to load its current quote and stored historical observations." /></section> : quoteState.loading ? <section className="content-section"><StateMessage type="loading" title={`Loading ${symbol}`} detail="Fetching the latest quote and stored historical observations." /></section> : quoteState.error ? <section className="content-section"><StateMessage type="error" title="Stock quote unavailable" detail={quoteState.error} /></section> : quoteAvailable && <>
      <section className="stock-hero"><div className="stock-identity"><div className="company-monogram">{(symbol || '?').slice(0, 1)}</div><div><div className="eyebrow">NSE LISTED EQUITY</div><h2>{stock.symbol || symbol}</h2><p>{company || 'Company name not provided by the data source'}</p></div></div><div className="hero-quote"><div className="hero-last">{currency(stock.lastTradedPrice)}</div><div className={`hero-change ${changePositive ? 'positive' : 'negative'}`}>{changePositive ? '↗' : '↘'} {number(stock.change)} ({number(stock.perChange)}%) <span>day change</span></div></div><div className="quote-timestamp"><Icon name="clock" size={15} />Quote time · {date(stock.latestTimestamp || quote.updatedAt, { hour: '2-digit', minute: '2-digit', day: '2-digit', month: 'short', year: 'numeric' })}</div></section>
      <section className="content-section metrics-section"><div className="section-heading"><div><div className="eyebrow">TRADING SNAPSHOT</div><h2>Key quote details</h2></div><span className="section-meta">Values from quote endpoint</span></div><div className="metrics-grid"><Metric label="Open" value={currency(stock.openPrice)} /><Metric label="Previous close" value={currency(stock.preClosePrice)} /><Metric label="Day high" value={currency(stock.highPrice)} /><Metric label="Day low" value={currency(stock.lowPrice)} /><Metric label="Volume" value={number(stock.volume, 0)} /><Metric label="Traded value" value={currency(stock.value)} /><Metric label="52-week high" value={currency(stock.fiftyTwoWeekHigh)} /><Metric label="52-week low" value={currency(stock.fiftyTwoWeekLow)} /></div></section>
      <section className="content-section history-section"><div className="section-heading"><div><div className="eyebrow">DATABASE OBSERVATIONS</div><h2>Historical price</h2><p className="section-description">Stored quote snapshots returned by the historical research API.</p></div><span className="observation-count">{historyState.loading ? 'Loading…' : `${number(summary.observation_count ?? observations.length, 0)} observations`}</span></div>
        {historyState.loading ? <StateMessage type="loading" title="Loading stored history" detail="Reading saved observations for this instrument." /> : historyState.error && !historyState.empty ? <StateMessage type="error" title="History unavailable" detail={historyState.error} /> : historyState.empty || !observations.length ? <StateMessage title="No stored history yet" detail={historyState.error || `No historical quote observations are stored for ${symbol}. New observations appear after they are saved by the data pipeline.`} /> : <><div className="history-summary"><span>From <strong>{summary.earliest_market_timestamp ? date(summary.earliest_market_timestamp) : '—'}</strong></span><span>Through <strong>{summary.latest_market_timestamp ? date(summary.latest_market_timestamp) : '—'}</strong></span><span>Latest stored <strong>{currency(summary.latest_stored_price)}</strong></span></div><PriceChart observations={observations} /><div className="table-scroll history-table-wrap"><table className="data-table history-table"><thead><tr><th>Market timestamp</th><th>Open</th><th>High</th><th>Low</th><th>Close / LTP</th><th>Change %</th><th>Volume</th><th>Retrieved</th></tr></thead><tbody>{observations.map((row, index) => <tr key={`${row.retrieved_at}-${index}`}><td>{date(row.market_timestamp, { day: '2-digit', month: 'short', year: '2-digit', hour: '2-digit', minute: '2-digit' })}</td><td>{currency(row.open_price)}</td><td>{currency(row.high_price)}</td><td>{currency(row.low_price)}</td><td className="price-cell">{currency(row.last_traded_price)}</td><td className={Number(row.change_percent) >= 0 ? 'positive' : 'negative'}>{number(row.change_percent)}%</td><td>{number(row.volume, 0)}</td><td>{date(row.retrieved_at, { day: '2-digit', month: 'short', year: '2-digit', hour: '2-digit', minute: '2-digit' })}</td></tr>)}</tbody></table></div></>}
      </section>
    </>}
  </>
}

export default function App() {
  const [page, setPage] = useState('overview')
  const [mobileNav, setMobileNav] = useState(false)
  const [query, setQuery] = useState('')
  const [symbol, setSymbol] = useState('')
  const [searching, setSearching] = useState(false)
  const [indices, setIndices] = useState([])
  const [indicesState, setIndicesState] = useState({ loading: true, error: '' })
  const [gainers, setGainers] = useState([])
  const [gainersState, setGainersState] = useState({ loading: true, error: '' })
  const [breadth, setBreadth] = useState(null)
  const [breadthState, setBreadthState] = useState({ loading: true, error: '' })
  const [quote, setQuote] = useState(null)
  const [quoteState, setQuoteState] = useState({ loading: false, error: '' })
  const [history, setHistory] = useState(null)
  const [historyState, setHistoryState] = useState({ loading: false, error: '', empty: false })

  useEffect(() => {
    let active = true
    api('/api/market/indices').then(data => { if (active) { setIndices(data); setIndicesState({ loading: false, error: '' }) } }).catch(error => { if (active) setIndicesState({ loading: false, error: error.message }) })
    api('/api/market/gainers?limit=10').then(data => { if (active) { setGainers(flatten(data)); setGainersState({ loading: false, error: data?.error || '' }) } }).catch(error => { if (active) setGainersState({ loading: false, error: error.message }) })
    api('/api/market/breadth').then(data => { if (active) { setBreadth(data); setBreadthState({ loading: false, error: data?.error || '' }) } }).catch(error => { if (active) setBreadthState({ loading: false, error: error.message }) })
    return () => { active = false }
  }, [])

  const research = useCallback(async requested => {
    const cleaned = requested.trim().toUpperCase()
    if (!cleaned) return
    setSearching(true)
    setPage('research')
    setSymbol(cleaned)
    setQuery(cleaned)
    setQuote(null)
    setHistory(null)
    setQuoteState({ loading: true, error: '' })
    setHistoryState({ loading: true, error: '', empty: false })
    const quoteTask = api(`/api/stocks/${encodeURIComponent(cleaned)}`)
    const historyTask = api(`/api/stocks/${encodeURIComponent(cleaned)}/history?limit=100`)
    const [quoteResult, historyResult] = await Promise.allSettled([quoteTask, historyTask])
    if (quoteResult.status === 'fulfilled') {
      setQuote(quoteResult.value)
      setQuoteState({ loading: false, error: quoteResult.value?.error || '' })
    } else setQuoteState({ loading: false, error: quoteResult.reason.message })
    if (historyResult.status === 'fulfilled') {
      setHistory(historyResult.value)
      setHistoryState({ loading: false, error: '', empty: false })
    } else {
      const message = historyResult.reason.message
      setHistoryState({ loading: false, error: message, empty: message.toLowerCase().includes('no historical observations') })
    }
    setSearching(false)
  }, [])

  return <div className="app-shell"><Sidebar page={page} onNavigate={setPage} open={mobileNav} onClose={() => setMobileNav(false)} /><div className="main-shell"><Topbar page={page} symbol={symbol} onMenu={() => setMobileNav(true)} /><main className="main-content">{page === 'overview' ? <OverviewPage indices={indices} indicesState={indicesState} gainers={gainers} gainersState={gainersState} breadth={breadth} breadthState={breadthState} query={query} setQuery={setQuery} onSearch={() => research(query)} searching={searching} onSelect={research} /> : <StockDetailPage symbol={symbol} query={query} setQuery={setQuery} onSearch={() => research(query)} searching={searching} quote={quote} quoteState={quoteState} history={history} historyState={historyState} />}</main></div></div>
}

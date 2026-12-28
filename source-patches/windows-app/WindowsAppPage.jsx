import { useEffect, useState } from 'react'
import './WindowsAppPage.css'

const LOGO_URL = '/app-assets/newstally-launcher-icon.png'
const FALLBACK_X64 = '/downloads/NewsTally-Windows-x64.msix'
const FALLBACK_ARM64 = '/downloads/NewsTally-Windows-arm64.msix'
const FALLBACK_BUNDLE = '/downloads/NewsTally-Windows.msixbundle'

function formatBytes(value) {
  const bytes = Number(value)
  if (!Number.isFinite(bytes) || bytes <= 0) return ''
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function formatDate(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }).format(date)
}

function isValidPackage(pkg) {
  return Boolean(
    pkg &&
    typeof pkg.downloadUrl === 'string' &&
    pkg.downloadUrl.startsWith('https://github.com/newstally/newstally-android-builder/releases/download/') &&
    typeof pkg.sha256 === 'string' &&
    /^[a-f0-9]{64}$/i.test(pkg.sha256) &&
    Number.isSafeInteger(pkg.fileSizeBytes) &&
    pkg.fileSizeBytes > 0
  )
}

export default function WindowsAppPage() {
  const [release, setRelease] = useState(null)
  const [checked, setChecked] = useState(false)

  useEffect(() => {
    let active = true
    const controller = new AbortController()

    fetch('/windows/latest.json', {
      cache: 'no-store',
      headers: { accept: 'application/json' },
      signal: controller.signal,
    }).then(async response => {
      if (!response.ok) throw new Error('No published Windows package yet')
      return response.json()
    }).then(data => {
      if (!active || !data || typeof data.version !== 'string') return
      if (!isValidPackage(data?.packages?.x64) && !isValidPackage(data?.packages?.arm64)) {
        throw new Error('Windows release metadata is incomplete.')
      }
      setRelease(data)
      setChecked(true)
    }).catch(() => {
      if (active) {
        setRelease(null)
        setChecked(true)
      }
    })

    document.body.classList.add('nt-win-page-active')
    const originalTitle = document.title
    document.title = 'NewsTally for Windows — Download Official Desktop App'
    let description = document.querySelector('meta[name="description"]')
    const createdDescription = !description
    if (!description) {
      description = document.createElement('meta')
      description.name = 'description'
      document.head.appendChild(description)
    }
    const originalDescription = description.getAttribute('content')
    description.setAttribute(
      'content',
      'Download NewsTally for Windows (WinUI 3 / .NET 10) for Windows 10 and Windows 11. Breaking news, Live News, Daybook, Education, smart search and NewsTally AI.'
    )

    return () => {
      active = false
      controller.abort()
      document.body.classList.remove('nt-win-page-active')
      document.title = originalTitle
      if (createdDescription) description.remove()
      else if (originalDescription !== null) description.setAttribute('content', originalDescription)
    }
  }, [])

  const x64Pkg = isValidPackage(release?.packages?.x64) ? release.packages.x64 : null
  const arm64Pkg = isValidPackage(release?.packages?.arm64) ? release.packages.arm64 : null
  const bundlePkg = isValidPackage(release?.packages?.bundle) ? release.packages.bundle : null
  const ready = Boolean(x64Pkg || arm64Pkg)
  const builtDate = formatDate(release?.builtAt)
  const isUnsigned = release?.signingStatus !== 'store-signed' && release?.signingStatus !== 'signed'

  return (
    <div className="nt-win-page">
      <div className="nt-win-topline">
        <a className="nt-win-back" href="/en" aria-label="Back to NewsTally home">
          <i className="fas fa-arrow-left" aria-hidden="true" />
          <span>NewsTally</span>
        </a>
        <span className="nt-win-official">
          <i className="fas fa-check-circle" aria-hidden="true" /> Native Windows App
        </span>
      </div>

      <section className="nt-win-main">
        <section className="nt-win-hero">
          <div className="nt-win-brand">
            <img src={LOGO_URL} alt="NewsTally logo" width="88" height="88" />
          </div>
          <p className="nt-win-eyebrow">NEWS, WITHOUT THE NOISE</p>
          <h1>NewsTally for Windows</h1>
          <p className="nt-win-lede">
            A real native Windows desktop app built with WinUI 3 and .NET 10 — fast news feed, Live News,
            smart search, Daybook, Education, and NewsTally AI.
          </p>

          <div className="nt-win-chips">
            <span><i className="fab fa-windows" aria-hidden="true" /> Windows 10 &amp; 11</span>
            <span><i className="fas fa-microchip" aria-hidden="true" /> x64 &amp; ARM64</span>
            <span><i className="fas fa-flask" aria-hidden="true" /> Preview build</span>
            {release?.version && <span>Version {release.version}</span>}
          </div>

          {ready ? (
            <div className="nt-win-actions">
              {x64Pkg && (
                <a
                  className="nt-win-download"
                  href={x64Pkg.siteDownloadUrl || FALLBACK_X64}
                  download={x64Pkg.fileName || 'NewsTally-Windows-x64.msix'}
                >
                  <i className="fab fa-windows" aria-hidden="true" />
                  <span>
                    <strong>Download for Windows (x64)</strong>
                    <small>{formatBytes(x64Pkg.fileSizeBytes)} · Most Intel &amp; AMD PCs</small>
                  </span>
                  <i className="fas fa-arrow-down" aria-hidden="true" />
                </a>
              )}

              <div className="nt-win-secondary-row">
                {arm64Pkg && (
                  <a
                    className="nt-win-secondary"
                    href={arm64Pkg.siteDownloadUrl || FALLBACK_ARM64}
                    download={arm64Pkg.fileName || 'NewsTally-Windows-arm64.msix'}
                  >
                    <i className="fas fa-download" aria-hidden="true" />
                    <span>ARM64 MSIX{formatBytes(arm64Pkg.fileSizeBytes) ? ` · ${formatBytes(arm64Pkg.fileSizeBytes)}` : ''}</span>
                  </a>
                )}
                {bundlePkg && (
                  <a
                    className="nt-win-secondary"
                    href={bundlePkg.siteDownloadUrl || FALLBACK_BUNDLE}
                    download={bundlePkg.fileName || 'NewsTally-Windows.msixbundle'}
                  >
                    <i className="fas fa-box-archive" aria-hidden="true" />
                    <span>Universal Bundle{formatBytes(bundlePkg.fileSizeBytes) ? ` · ${formatBytes(bundlePkg.fileSizeBytes)}` : ''}</span>
                  </a>
                )}
              </div>
            </div>
          ) : (
            <div className="nt-win-unavailable" role="status">
              <i className={checked ? 'fas fa-clock' : 'fas fa-circle-notch fa-spin'} aria-hidden="true" />
              <span>
                <strong>{checked ? 'Windows package is being prepared' : 'Checking latest Windows build…'}</strong>
                <small>
                  {checked
                    ? 'Please check back soon. The download will appear here once the verified MSIX build is published.'
                    : 'Looking for the latest official Windows MSIX package.'}
                </small>
              </span>
            </div>
          )}

          {ready && builtDate && <p className="nt-win-updated">Updated {builtDate}</p>}

          {ready && isUnsigned && (
            <div className="nt-win-notice" role="note">
              <i className="fas fa-triangle-exclamation" aria-hidden="true" />
              <div>
                <strong>Early access unsigned preview</strong>
                <p>
                  This CI build is an unsigned MSIX package for testing and preview while Microsoft Store
                  Partner Center identity and signing are finalized. Standard Windows double-click install
                  requires a signed Store or code-signed package.
                </p>
              </div>
            </div>
          )}
        </section>

        <div className="nt-win-android-card">
          <span>ALSO AVAILABLE ON ANDROID</span>
          <a href="/apk">
            <strong>Get NewsTally for Android</strong>
            <small>Signed APK with built-in updates for Android 7.0+ devices.</small>
            <i className="fas fa-arrow-right" aria-hidden="true" />
          </a>
        </div>

        <section className="nt-win-features" aria-label="Windows app features">
          <article>
            <span><i className="fas fa-bolt" aria-hidden="true" /></span>
            <div>
              <h2>True native WinUI 3</h2>
              <p>Built with C#, XAML, .NET 10, and Windows App SDK 2.7.2 — not a browser wrapper or PWA.</p>
            </div>
          </article>
          <article>
            <span><i className="fas fa-layer-group" aria-hidden="true" /></span>
            <div>
              <h2>Complete NewsTally feed</h2>
              <p>For You, Latest News, Live News, Trending, Daybook, Education, and NewsTally AI.</p>
            </div>
          </article>
          <article>
            <span><i className="fas fa-keyboard" aria-hidden="true" /></span>
            <div>
              <h2>Desktop-ready controls</h2>
              <p>Adaptive layout, light/dark/system themes, Ctrl+K search, Ctrl+R refresh, and local bookmarks.</p>
            </div>
          </article>
        </section>

        <section className="nt-win-install">
          <h2>Package details &amp; verification</h2>
          <ol>
            <li><span>1</span> Choose <strong>x64</strong> for most Intel/AMD PCs or <strong>ARM64</strong> for Snapdragon/Arm Windows devices.</li>
            <li><span>2</span> Verify the file integrity in PowerShell using <code>Get-FileHash .\NewsTally-Windows-x64.msix -Algorithm SHA256</code>.</li>
            <li><span>3</span> Store-signed one-click installation will roll out once the Microsoft Store listing goes live.</li>
          </ol>

          {ready && (x64Pkg?.sha256 || arm64Pkg?.sha256 || bundlePkg?.sha256) && (
            <div className="nt-win-checksums">
              <h3>SHA-256 checksums</h3>
              {x64Pkg?.sha256 && <p><strong>x64:</strong> <code>{x64Pkg.sha256}</code></p>}
              {arm64Pkg?.sha256 && <p><strong>ARM64:</strong> <code>{arm64Pkg.sha256}</code></p>}
              {bundlePkg?.sha256 && <p><strong>Bundle:</strong> <code>{bundlePkg.sha256}</code></p>}
            </div>
          )}

          <p className="nt-win-safety">
            <i className="fas fa-shield-halved" aria-hidden="true" /> Download NewsTally only from{' '}
            <strong>newstally.in</strong>. Source and build metadata are verified through the official NewsTally release pipeline.
          </p>
        </section>

        <footer className="nt-win-footer">
          <span>© {new Date().getFullYear()} NewsTally</span>
          <a href="/en">Visit NewsTally</a>
          <a href="/apk">Android App</a>
          <a href="/privacy">Privacy</a>
          <a href="/media-kit">Media Kit</a>
        </footer>
      </section>
    </div>
  )
}

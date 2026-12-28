import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

const root = resolve(process.cwd())

describe('NewsTally Windows /app page', () => {
  it('registers /app as a standalone route outside locale prefixes without breaking /apk', () => {
    const appSource = readFileSync(resolve(root, 'src/App.jsx'), 'utf8')
    expect(appSource).toContain("import WindowsAppPage from './pages/WindowsAppPage'")
    expect(appSource).toContain("currentPath === '/apk' || currentPath === '/app'")
    expect(appSource).toContain('<Route path="/app"')
    expect(appSource).toContain('<Route path="/apk"')
  })

  it('configures stable Windows download redirects without modifying the Android APK redirect', () => {
    const netlify = readFileSync(resolve(root, 'netlify.toml'), 'utf8')
    const redirects = readFileSync(resolve(root, 'public/_redirects'), 'utf8')

    expect(netlify).toContain('from = "/downloads/NewsTally.apk"')
    expect(netlify).toContain('from = "/downloads/NewsTally-Windows-x64.msix"')
    expect(netlify).toContain('from = "/downloads/NewsTally-Windows-arm64.msix"')
    expect(netlify).toContain('from = "/downloads/NewsTally-Windows.msixbundle"')

    expect(redirects).toContain('/downloads/NewsTally.apk ')
    expect(redirects).toContain('/downloads/NewsTally-Windows-x64.msix ')
    expect(redirects).toContain('/downloads/NewsTally-Windows-arm64.msix ')
    expect(redirects).toContain('/downloads/NewsTally-Windows.msixbundle ')
  })

  it('fetches Windows release metadata and stays honest about unsigned preview status', () => {
    const page = readFileSync(resolve(root, 'src/pages/WindowsAppPage.jsx'), 'utf8')
    expect(page).toContain("fetch('/windows/latest.json'")
    expect(page).toContain('NewsTally for Windows')
    expect(page).toContain('Early access unsigned preview')
    expect(page).toContain('href="/apk"')
  })
})

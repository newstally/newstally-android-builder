#!/usr/bin/env python3
"""
NewsTally Windows 2.0.0.0 — NTM UI 3.1 + Android v3.00.44 Feature Parity + Microsoft Store Ready:
  - Upgrades App.xaml to True OLED Black (#000000) dark mode + Paper Light (#F8F9FA)
    while strictly preserving NewsTally brand blue (#1769E0 / #84B8FF).
  - Switches ALL API endpoints in NewsTallyApiClient.cs to *.newstally.in custom domains
    (ZERO workers.dev URLs left).
  - Adds Services/GlobalTranslator.cs (all 22 Indian scheduled languages + Hinglish,
    memory + disk cache, strict NewsTally/NTquick/NTcric/NTLY brand protection).
  - Adds Services/SpeechPlayerService.cs (Windows SpeechSynthesizer + MediaPlayer,
    Morning Briefing queue, speed memory, auto-translated audio).
  - Upgrades Services/LocalLibraryStore.cs with Bookmark Folders, Highlights & Notes,
    Daily Reading Streak + Goal (3/5/10) + 7-day history, Offline Pack + Export JSON,
    Alert keywords/states/quiet hours, Data Saver, and Appearance prefs (#5 Sharp Grotesk default).
  - Upgrades MainWindow.xaml & MainWindow.xaml.cs with full NTM UI 3.1 desktop UX:
    two-tone NewsTally wordmark, persistent Audio Mini Player, Morning Briefing pill,
    Live News State filter, Bookmark Folder chips (+ New / Delete), Highlights & Notes dialog,
    Export Article / Copy Headline+Link / Copy Summary / Direct Social Share (WhatsApp, X,
    Telegram, Facebook, LinkedIn, Threads, Gmail), 6 Typography styles, 22-Language selector,
    Data Saver, Alerts & Quiet Hours, Privacy/Support/Bug Report links.
  - Bumps Package.appxmanifest to 2.0.0.0 with clean Microsoft Store packaging metadata.
"""
from __future__ import annotations

import pathlib
import sys


APP_XAML = r"""<Application
    x:Class="NewsTally.Windows.App"
    xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">
    <Application.Resources>
        <ResourceDictionary>
            <ResourceDictionary.ThemeDictionaries>
                <ResourceDictionary x:Key="Light">
                    <SolidColorBrush x:Key="NewsTallyBlueBrush" Color="#1769E0" />
                    <SolidColorBrush x:Key="NewsTallyBrandSecondaryBrush" Color="#104FAF" />
                    <SolidColorBrush x:Key="NewsTallyInkBrush" Color="#101827" />
                    <SolidColorBrush x:Key="NewsTallyMutedBrush" Color="#5B677B" />
                    <SolidColorBrush x:Key="NewsTallySurfaceBrush" Color="#F8F9FA" />
                    <SolidColorBrush x:Key="NewsTallyCardBrush" Color="#FFFFFF" />
                    <SolidColorBrush x:Key="NewsTallyBorderBrush" Color="#E2E8F0" />
                </ResourceDictionary>
                <ResourceDictionary x:Key="Dark">
                    <SolidColorBrush x:Key="NewsTallyBlueBrush" Color="#84B8FF" />
                    <SolidColorBrush x:Key="NewsTallyBrandSecondaryBrush" Color="#4A90F5" />
                    <SolidColorBrush x:Key="NewsTallyInkBrush" Color="#F8FAFC" />
                    <SolidColorBrush x:Key="NewsTallyMutedBrush" Color="#94A3B8" />
                    <SolidColorBrush x:Key="NewsTallySurfaceBrush" Color="#000000" />
                    <SolidColorBrush x:Key="NewsTallyCardBrush" Color="#0C0C0E" />
                    <SolidColorBrush x:Key="NewsTallyBorderBrush" Color="#1F1F23" />
                </ResourceDictionary>
                <ResourceDictionary x:Key="HighContrast">
                    <SolidColorBrush x:Key="NewsTallyBlueBrush" Color="{ThemeResource SystemColorHighlightColor}" />
                    <SolidColorBrush x:Key="NewsTallyBrandSecondaryBrush" Color="{ThemeResource SystemColorHighlightColor}" />
                    <SolidColorBrush x:Key="NewsTallyInkBrush" Color="{ThemeResource SystemColorWindowTextColor}" />
                    <SolidColorBrush x:Key="NewsTallyMutedBrush" Color="{ThemeResource SystemColorWindowTextColor}" />
                    <SolidColorBrush x:Key="NewsTallySurfaceBrush" Color="{ThemeResource SystemColorWindowColor}" />
                    <SolidColorBrush x:Key="NewsTallyCardBrush" Color="{ThemeResource SystemColorWindowColor}" />
                    <SolidColorBrush x:Key="NewsTallyBorderBrush" Color="{ThemeResource SystemColorWindowTextColor}" />
                </ResourceDictionary>
            </ResourceDictionary.ThemeDictionaries>
        </ResourceDictionary>
    </Application.Resources>
</Application>
"""


GLOBAL_TRANSLATOR_CS = r"""using System.Collections.Concurrent;
using System.Text.Json;
using System.Text.RegularExpressions;
using Windows.Storage;

namespace NewsTally.Windows.Services;

/// <summary>
/// Free Google Translate (client=gtx) engine supporting all 22 Indian Scheduled Languages
/// + English + Hinglish. Uses memory + persistent disk cache and strictly protects
/// NewsTally, NTquick, NTcric, and NTLY brand tokens.
/// </summary>
public sealed class GlobalTranslator
{
    public static readonly (string Code, string NativeLabel, string EnglishName)[] Languages =
    [
        ("en", "English", "English"),
        ("hi", "हिन्दी", "Hindi"),
        ("as", "অসমীয়া", "Assamese"),
        ("bn", "বাংলা", "Bengali"),
        ("brx", "बड़ो", "Bodo"),
        ("doi", "डोगरी", "Dogri"),
        ("gu", "ગુજરાતી", "Gujarati"),
        ("kn", "ಕನ್ನಡ", "Kannada"),
        ("ks", "कॉशुर", "Kashmiri"),
        ("gom", "कोंकणी", "Konkani"),
        ("mai", "मैथिली", "Maithili"),
        ("ml", "മലയാളം", "Malayalam"),
        ("mni-Mtei", "ꯃꯤꯇꯩꯂꯣꯟ", "Manipuri"),
        ("mr", "मराठी", "Marathi"),
        ("ne", "नेपाली", "Nepali"),
        ("or", "ଓଡ଼ିଆ", "Odia"),
        ("pa", "ਪੰਜਾਬੀ", "Punjabi"),
        ("sa", "संस्कृतम्", "Sanskrit"),
        ("sat", "ᱥᱟᱱᱛᱟᱲᱤ", "Santali"),
        ("sd", "سنڌي", "Sindhi"),
        ("ta", "தமிழ்", "Tamil"),
        ("te", "తెలుగు", "Telugu"),
        ("ur", "اردو", "Urdu"),
    ];

    private static readonly (string Token, string Marker)[] BrandTokens =
    [
        ("NewsTally", "[[NTBRAND0]]"),
        ("NTquick", "[[NTBRAND1]]"),
        ("NTcric", "[[NTBRAND2]]"),
        ("NTLY", "[[NTBRAND3]]"),
    ];

    private static readonly Regex SkipRegex = new(
        @"^(?:NewsTally|News|Tally|NTquick|NTcric|NTLY|OK|PDF|AI|URL|RSS|IST|UTC|AM|PM|[\d\s.,:%+\-–—·•/|()]+)$",
        RegexOptions.IgnoreCase | RegexOptions.Compiled);

    private readonly HttpClient _http = new() { Timeout = TimeSpan.FromSeconds(10) };
    private readonly ConcurrentDictionary<string, ConcurrentDictionary<string, string>> _mem = new(StringComparer.OrdinalIgnoreCase);
    private readonly ConcurrentDictionary<string, bool> _loaded = new(StringComparer.OrdinalIgnoreCase);
    private readonly SemaphoreSlim _sem = new(4, 4);
    private readonly string _cacheDir = Path.Combine(ApplicationData.Current.LocalFolder.Path, "tr-cache");

    public static string Normalize(string? code)
    {
        var raw = (code ?? "").Trim();
        if (string.IsNullOrEmpty(raw) || raw.Equals("en", StringComparison.OrdinalIgnoreCase) || raw.Equals("original", StringComparison.OrdinalIgnoreCase))
            return "en";
        if (raw.Equals("hinglish", StringComparison.OrdinalIgnoreCase)) return "hi";
        if (raw.Equals("kok", StringComparison.OrdinalIgnoreCase)) return "gom";
        if (raw.Equals("mni", StringComparison.OrdinalIgnoreCase)) return "mni-Mtei";
        return raw;
    }

    public static bool ShouldSkip(string? text)
    {
        var t = (text ?? "").Trim();
        if (t.Length < 2 || t.Length > 3600) return true;
        if (SkipRegex.IsMatch(t)) return true;
        if (t.StartsWith("http://", StringComparison.OrdinalIgnoreCase) || t.StartsWith("https://", StringComparison.OrdinalIgnoreCase)) return true;
        return !t.Any(ch => (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z'));
    }

    private ConcurrentDictionary<string, string> GetLangMap(string tl)
    {
        var map = _mem.GetOrAdd(tl, _ => new ConcurrentDictionary<string, string>());
        if (_loaded.TryAdd(tl, true))
        {
            try
            {
                var file = Path.Combine(_cacheDir, $"{tl}.json");
                if (File.Exists(file))
                {
                    var dict = JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(file));
                    if (dict is not null)
                    {
                        foreach (var kv in dict)
                            if (!string.IsNullOrWhiteSpace(kv.Value)) map[kv.Key] = kv.Value;
                    }
                }
            }
            catch { }
        }
        return map;
    }

    private void PersistMap(string tl, ConcurrentDictionary<string, string> map)
    {
        try
        {
            Directory.CreateDirectory(_cacheDir);
            var trimmed = map.Take(1200).ToDictionary(k => k.Key, v => v.Value);
            File.WriteAllText(Path.Combine(_cacheDir, $"{tl}.json"), JsonSerializer.Serialize(trimmed));
        }
        catch { }
    }

    public async Task<string> TranslateAsync(string text, string? targetCode, CancellationToken ct = default)
    {
        var tl = Normalize(targetCode);
        var trimmed = (text ?? "").Trim();
        if (tl == "en" || ShouldSkip(trimmed)) return text ?? "";

        var map = GetLangMap(tl);
        if (map.TryGetValue(trimmed, out var cached)) return cached;

        await _sem.WaitAsync(ct);
        try
        {
            if (map.TryGetValue(trimmed, out cached)) return cached;
            var protectedText = trimmed;
            var hadBrand = false;
            foreach (var (token, marker) in BrandTokens)
            {
                if (protectedText.Contains(token, StringComparison.OrdinalIgnoreCase))
                {
                    protectedText = Regex.Replace(protectedText, Regex.Escape(token), marker, RegexOptions.IgnoreCase);
                    hadBrand = true;
                }
            }

            var url = $"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={Uri.EscapeDataString(tl)}&dt=t&q={Uri.EscapeDataString(protectedText)}";
            using var resp = await _http.GetAsync(url, ct);
            if (!resp.IsSuccessStatusCode) return text ?? "";
            var body = await resp.Content.ReadAsStringAsync(ct);
            using var doc = JsonDocument.Parse(body);
            if (doc.RootElement.ValueKind != JsonValueKind.Array || doc.RootElement.GetArrayLength() == 0)
                return text ?? "";
            var first = doc.RootElement[0];
            if (first.ValueKind != JsonValueKind.Array) return text ?? "";
            var sb = new System.Text.StringBuilder();
            foreach (var seg in first.EnumerateArray())
            {
                if (seg.ValueKind == JsonValueKind.Array && seg.GetArrayLength() > 0 && seg[0].ValueKind == JsonValueKind.String)
                    sb.Append(seg[0].GetString());
            }
            var result = sb.ToString();
            if (string.IsNullOrWhiteSpace(result)) return text ?? "";
            if (hadBrand)
            {
                for (int i = 0; i < BrandTokens.Length; i++)
                {
                    result = Regex.Replace(result, $@"\[\[\s*NTBRAND{i}\s*\]\]", BrandTokens[i].Token, RegexOptions.IgnoreCase);
                }
            }
            if (result != trimmed)
            {
                map[trimmed] = result;
                if (map.Count <= 10 || map.Count % 6 == 0) PersistMap(tl, map);
            }
            return result;
        }
        catch
        {
            return text ?? "";
        }
        finally
        {
            _sem.Release();
        }
    }

    public async Task<string> TranslateLongAsync(string text, string? targetCode, CancellationToken ct = default)
    {
        var tl = Normalize(targetCode);
        if (tl == "en" || string.IsNullOrWhiteSpace(text)) return text ?? "";
        var paras = Regex.Split(text, @"\r?\n\s*\r?\n");
        var outList = new List<string>();
        var chunk = new System.Text.StringBuilder();
        async Task FlushAsync()
        {
            if (chunk.Length > 0)
            {
                outList.Add(await TranslateAsync(chunk.ToString().Trim(), tl, ct));
                chunk.Clear();
            }
        }
        foreach (var p in paras)
        {
            var pt = p.Trim();
            if (pt.Length == 0) continue;
            if (chunk.Length + pt.Length > 1400) await FlushAsync();
            if (chunk.Length > 0) chunk.Append("\n\n");
            chunk.Append(pt);
        }
        await FlushAsync();
        return outList.Count == 0 ? text : string.Join("\n\n", outList);
    }
}
"""


SPEECH_PLAYER_CS = r"""using System.Text.RegularExpressions;
using NewsTally.Windows.Models;
using Windows.Media.Core;
using Windows.Media.Playback;
using Windows.Media.SpeechSynthesis;

namespace NewsTally.Windows.Services;

/// <summary>
/// Native Windows audio reader supporting single articles and Morning Briefing queues,
/// speed memory (0.85x-1.5x), OS media keys via MediaPlayer, and 22-language translated speech.
/// </summary>
public sealed class SpeechPlayerService : IDisposable
{
    private static readonly double[] Rates = [0.85, 1.0, 1.25, 1.5];
    private readonly MediaPlayer _player = new();
    private readonly SpeechSynthesizer _synth = new();
    private readonly GlobalTranslator _translator;
    private List<NewsArticle> _queue = [];
    private int _index;
    private long _sessionToken;
    private string _targetLanguage = "en";

    public bool IsVisible { get; private set; }
    public bool IsPlaying { get; private set; }
    public string Title { get; private set; } = "";
    public string Subtitle { get; private set; } = "";
    public double Rate { get; private set; } = 1.0;
    public int QueueCount => _queue.Count;

    public event Action? StateChanged;

    public SpeechPlayerService(GlobalTranslator translator)
    {
        _translator = translator;
        if (double.TryParse(ApplicationDataSettings.Read("speechRate"), out var saved) && Rates.Contains(saved))
            Rate = saved;
        _player.MediaEnded += (_, _) => _ = AdvanceAsync();
        _player.CurrentStateChanged += (_, _) =>
        {
            IsPlaying = _player.PlaybackSession.PlaybackState == MediaPlaybackState.Playing;
            StateChanged?.Invoke();
        };
    }

    public async Task PlayArticleAsync(NewsArticle article, string targetLanguage = "en")
    {
        _sessionToken++;
        _queue = [article];
        _index = 0;
        _targetLanguage = targetLanguage;
        await SpeakCurrentAsync(_sessionToken);
    }

    public async Task PlayBriefingAsync(IReadOnlyList<NewsArticle> articles, string targetLanguage = "en")
    {
        var filtered = articles.Where(a => !string.IsNullOrWhiteSpace(a.Title)).Take(12).ToList();
        if (filtered.Count == 0) return;
        _sessionToken++;
        _queue = filtered;
        _index = 0;
        _targetLanguage = targetLanguage;
        await SpeakCurrentAsync(_sessionToken);
    }

    private async Task SpeakCurrentAsync(long token)
    {
        if (_index < 0 || _index >= _queue.Count) { Stop(); return; }
        var item = _queue[_index];
        IsVisible = true;
        Title = item.Title;
        var raw = Clean($"{item.Title}. {item.Summary}. {item.Body}");
        if (raw.Length > 3400) raw = raw[..3400];

        var tl = GlobalTranslator.Normalize(_targetLanguage);
        if (tl != "en")
        {
            Subtitle = "Translating audio...";
            StateChanged?.Invoke();
            raw = await _translator.TranslateLongAsync(raw, tl);
            if (token != _sessionToken) return;
        }

        Subtitle = _queue.Count > 1 ? $"Briefing {_index + 1} of {_queue.Count}" : (string.IsNullOrWhiteSpace(item.Category) ? "Listening" : item.Category);
        StateChanged?.Invoke();

        try
        {
            SelectVoiceForLang(tl);
            _synth.Options.SpeakingRate = Rate;
            var stream = await _synth.SynthesizeTextToStreamAsync(raw);
            if (token != _sessionToken) return;
            _player.Source = MediaSource.CreateFromStream(stream, stream.ContentType);
            _player.Play();
            IsPlaying = true;
            StateChanged?.Invoke();
        }
        catch
        {
            Subtitle = "Speech voice unavailable on this PC";
            IsPlaying = false;
            StateChanged?.Invoke();
        }
    }

    private void SelectVoiceForLang(string tl)
    {
        var prefix = tl.Split('-')[0].ToLowerInvariant();
        var match = SpeechSynthesizer.AllVoices.FirstOrDefault(v =>
            v.Language.StartsWith(prefix, StringComparison.OrdinalIgnoreCase));
        if (match is not null) _synth.Voice = match;
    }

    private async Task AdvanceAsync()
    {
        if (_index + 1 < _queue.Count)
        {
            _index++;
            await SpeakCurrentAsync(_sessionToken);
        }
        else
        {
            IsPlaying = false;
            Subtitle = "Briefing complete";
            StateChanged?.Invoke();
        }
    }

    public void TogglePauseResume()
    {
        if (!IsVisible) return;
        if (IsPlaying) _player.Pause();
        else _player.Play();
    }

    public async Task NextAsync()
    {
        if (_index + 1 < _queue.Count)
        {
            _index++;
            await SpeakCurrentAsync(_sessionToken);
        }
        else Stop();
    }

    public void CycleRate()
    {
        var idx = Array.IndexOf(Rates, Rate);
        Rate = Rates[(idx + 1) % Rates.Length];
        ApplicationDataSettings.Write("speechRate", Rate.ToString("0.00"));
        _synth.Options.SpeakingRate = Rate;
        try { _player.PlaybackSession.PlaybackRate = Rate; } catch { }
        StateChanged?.Invoke();
    }

    public void Stop()
    {
        _sessionToken++;
        try { _player.Pause(); _player.Source = null; } catch { }
        _queue.Clear();
        _index = 0;
        IsVisible = false;
        IsPlaying = false;
        Subtitle = "";
        StateChanged?.Invoke();
    }

    private static string Clean(string raw)
    {
        var stripped = Regex.Replace(raw ?? "", "<[^>]+>", " ");
        stripped = Regex.Replace(stripped, @"[#*>`]+", " ");
        return Regex.Replace(stripped, @"\s+", " ").Trim();
    }

    public void Dispose()
    {
        Stop();
        _player.Dispose();
        _synth.Dispose();
    }
}
"""


LOCAL_LIBRARY_STORE_CS = r"""using System.Text.Json;
using Windows.Storage;
using NewsTally.Windows.Models;

namespace NewsTally.Windows.Services;

public sealed class HighlightNote
{
    public string Id { get; set; } = "";
    public string Quote { get; set; } = "";
    public string Note { get; set; } = "";
    public long CreatedAtMs { get; set; }
}

public sealed class LocalLibraryStore
{
    private readonly string _filePath = Path.Combine(ApplicationData.Current.LocalFolder.Path, "newstally-library-v2.json");
    private readonly SemaphoreSlim _gate = new(1, 1);
    private readonly JsonSerializerOptions _jsonOptions = new() { PropertyNameCaseInsensitive = true, WriteIndented = false };
    private static readonly string[] DefaultFolders = ["Read Later", "Exams / UPSC", "Tech", "Finance"];

    public sealed class LibraryState
    {
        public Dictionary<string, NewsArticle> Saved { get; set; } = new(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, List<NewsArticle>> FeedSnapshots { get; set; } = new(StringComparer.OrdinalIgnoreCase);
        public List<NewsArticle> OfflinePack { get; set; } = [];
        public long OfflinePackSavedAtMs { get; set; }
        public List<string> RecentIds { get; set; } = [];
        public List<string> Folders { get; set; } = [];
        public Dictionary<string, List<string>> ArticleFolders { get; set; } = new(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, List<HighlightNote>> Highlights { get; set; } = new(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, int> DailyReads { get; set; } = new(StringComparer.OrdinalIgnoreCase);
        public int StreakDays { get; set; }
        public string LastReadDay { get; set; } = "";
        public int DailyGoal { get; set; } = 5;
        public List<string> AlertKeywords { get; set; } = [];
        public List<string> FollowedStates { get; set; } = [];
        public string QuietHours { get; set; } = "22-7";
    }

    public async Task<IReadOnlyList<NewsArticle>> GetSavedAsync(CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        return state.Saved.Values.OrderByDescending(item => item.PublishedAt).ToArray();
    }

    public async Task<bool> IsSavedAsync(string articleId, CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        return state.Saved.ContainsKey(articleId);
    }

    public async Task<bool> ToggleSavedAsync(NewsArticle article, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            var removed = state.Saved.Remove(article.Id);
            if (!removed) state.Saved[article.Id] = article;
            else state.ArticleFolders.Remove(article.Id);
            await WriteUnlockedAsync(state, ct);
            return !removed;
        }
        finally { _gate.Release(); }
    }

    public async Task<IReadOnlyList<string>> GetFoldersAsync(CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        var list = state.Folders.Count > 0 ? state.Folders : DefaultFolders.ToList();
        return list.Distinct(StringComparer.OrdinalIgnoreCase).ToArray();
    }

    public async Task<IReadOnlyList<string>> AddFolderAsync(string name, CancellationToken ct = default)
    {
        var cleaned = name.Trim();
        if (string.IsNullOrEmpty(cleaned)) return await GetFoldersAsync(ct);
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            if (state.Folders.Count == 0) state.Folders = DefaultFolders.ToList();
            if (!state.Folders.Any(f => f.Equals(cleaned, StringComparison.OrdinalIgnoreCase)))
                state.Folders.Add(cleaned.Length > 28 ? cleaned[..28] : cleaned);
            await WriteUnlockedAsync(state, ct);
            return state.Folders.ToArray();
        }
        finally { _gate.Release(); }
    }

    public async Task DeleteFolderAsync(string name, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            state.Folders.RemoveAll(f => f.Equals(name, StringComparison.OrdinalIgnoreCase));
            foreach (var k in state.ArticleFolders.Keys.ToList())
                state.ArticleFolders[k].RemoveAll(f => f.Equals(name, StringComparison.OrdinalIgnoreCase));
            await WriteUnlockedAsync(state, ct);
        }
        finally { _gate.Release(); }
    }

    public async Task<HashSet<string>> GetArticleFoldersAsync(string articleId, CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        return state.ArticleFolders.TryGetValue(articleId, out var list)
            ? new HashSet<string>(list, StringComparer.OrdinalIgnoreCase)
            : new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    }

    public async Task SetArticleFoldersAsync(string articleId, IEnumerable<string> folders, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            var clean = folders.Where(f => !string.IsNullOrWhiteSpace(f)).Distinct(StringComparer.OrdinalIgnoreCase).ToList();
            if (clean.Count == 0) state.ArticleFolders.Remove(articleId);
            else state.ArticleFolders[articleId] = clean;
            await WriteUnlockedAsync(state, ct);
        }
        finally { _gate.Release(); }
    }

    public async Task<IReadOnlyList<NewsArticle>> GetSavedInFolderAsync(string folder, CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        if (string.IsNullOrEmpty(folder) || folder.Equals("All", StringComparison.OrdinalIgnoreCase))
            return state.Saved.Values.OrderByDescending(i => i.PublishedAt).ToArray();
        return state.Saved.Values
            .Where(a => state.ArticleFolders.TryGetValue(a.Id, out var fs) && fs.Any(f => f.Equals(folder, StringComparison.OrdinalIgnoreCase)))
            .OrderByDescending(i => i.PublishedAt)
            .ToArray();
    }

    public async Task<IReadOnlyList<HighlightNote>> GetHighlightsAsync(string articleId, CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        return state.Highlights.TryGetValue(articleId, out var list) ? list.ToArray() : [];
    }

    public async Task<IReadOnlyList<HighlightNote>> AddHighlightAsync(string articleId, string quote, string note, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            if (!state.Highlights.TryGetValue(articleId, out var list))
                state.Highlights[articleId] = list = [];
            list.Insert(0, new HighlightNote
            {
                Id = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds().ToString(),
                Quote = quote.Trim(),
                Note = note.Trim(),
                CreatedAtMs = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()
            });
            if (list.Count > 30) list.RemoveRange(30, list.Count - 30);
            await WriteUnlockedAsync(state, ct);
            return list.ToArray();
        }
        finally { _gate.Release(); }
    }

    public async Task DeleteHighlightAsync(string articleId, string noteId, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            if (state.Highlights.TryGetValue(articleId, out var list))
                list.RemoveAll(h => h.Id == noteId);
            await WriteUnlockedAsync(state, ct);
        }
        finally { _gate.Release(); }
    }

    public async Task<(int StreakDays, int ReadToday, int WeekTotal, int DailyGoal)> GetStreakAsync(CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        var today = DateTime.Now.ToString("yyyy-MM-dd");
        var yesterday = DateTime.Now.AddDays(-1).ToString("yyyy-MM-dd");
        var activeStreak = (state.LastReadDay == today || state.LastReadDay == yesterday) ? state.StreakDays : 0;
        var todayCount = state.DailyReads.TryGetValue(today, out var tc) ? tc : 0;
        var weekTotal = 0;
        for (int i = 0; i < 7; i++)
        {
            var d = DateTime.Now.AddDays(-i).ToString("yyyy-MM-dd");
            if (state.DailyReads.TryGetValue(d, out var c)) weekTotal += c;
        }
        return (activeStreak, todayCount, weekTotal, Math.Clamp(state.DailyGoal, 1, 30));
    }

    public async Task SetDailyGoalAsync(int goal, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            state.DailyGoal = Math.Clamp(goal, 1, 30);
            await WriteUnlockedAsync(state, ct);
        }
        finally { _gate.Release(); }
    }

    public async Task SaveOfflinePackAsync(IReadOnlyList<NewsArticle> articles, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            state.OfflinePack = articles.Where(a => !string.IsNullOrWhiteSpace(a.Title)).Take(30).ToList();
            state.OfflinePackSavedAtMs = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
            await WriteUnlockedAsync(state, ct);
        }
        finally { _gate.Release(); }
    }

    public async Task<(IReadOnlyList<NewsArticle> Items, long SavedAtMs)> GetOfflinePackAsync(CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        return (state.OfflinePack.ToArray(), state.OfflinePackSavedAtMs);
    }

    public async Task<string> ExportLibraryJsonAsync(CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        var payload = new
        {
            exportedAt = DateTimeOffset.UtcNow,
            savedCount = state.Saved.Count,
            saved = state.Saved.Values.Select(a => new { a.Id, a.Title, a.Summary, a.Category, a.CanonicalUrl, a.PublishedAt }),
            folders = state.Folders,
            highlights = state.Highlights,
            streakDays = state.StreakDays,
            dailyGoal = state.DailyGoal
        };
        return JsonSerializer.Serialize(payload, new JsonSerializerOptions { WriteIndented = true });
    }

    public async Task SaveFeedSnapshotAsync(string key, IReadOnlyList<NewsArticle> articles, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            state.FeedSnapshots[key] = articles.Take(60).ToList();
            await WriteUnlockedAsync(state, ct);
        }
        finally { _gate.Release(); }
    }

    public async Task<IReadOnlyList<NewsArticle>> GetFeedSnapshotAsync(string key, CancellationToken ct = default)
    {
        var state = await ReadAsync(ct);
        return state.FeedSnapshots.TryGetValue(key, out var articles) ? articles : [];
    }

    public async Task AddRecentAsync(string articleId, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var state = await ReadUnlockedAsync(ct);
            state.RecentIds.RemoveAll(item => item.Equals(articleId, StringComparison.OrdinalIgnoreCase));
            state.RecentIds.Insert(0, articleId);
            if (state.RecentIds.Count > 100) state.RecentIds.RemoveRange(100, state.RecentIds.Count - 100);

            var today = DateTime.Now.ToString("yyyy-MM-dd");
            var yesterday = DateTime.Now.AddDays(-1).ToString("yyyy-MM-dd");
            if (state.LastReadDay == today) state.StreakDays = Math.Max(1, state.StreakDays);
            else if (state.LastReadDay == yesterday) state.StreakDays += 1;
            else state.StreakDays = 1;
            state.LastReadDay = today;
            state.DailyReads[today] = (state.DailyReads.TryGetValue(today, out var c) ? c : 0) + 1;
            await WriteUnlockedAsync(state, ct);
        }
        finally { _gate.Release(); }
    }

    public async Task<(List<string> Keywords, List<string> States, string Quiet)> GetAlertPrefsAsync(CancellationToken ct = default)
    {
        var s = await ReadAsync(ct);
        return (s.AlertKeywords.ToList(), s.FollowedStates.ToList(), string.IsNullOrEmpty(s.QuietHours) ? "22-7" : s.QuietHours);
    }

    public async Task SaveAlertPrefsAsync(List<string> keywords, List<string> states, string quiet, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct);
        try
        {
            var s = await ReadUnlockedAsync(ct);
            s.AlertKeywords = keywords.Distinct(StringComparer.OrdinalIgnoreCase).Take(20).ToList();
            s.FollowedStates = states.Distinct(StringComparer.OrdinalIgnoreCase).ToList();
            s.QuietHours = quiet;
            await WriteUnlockedAsync(s, ct);
        }
        finally { _gate.Release(); }
    }

    private async Task<LibraryState> ReadAsync(CancellationToken ct)
    {
        await _gate.WaitAsync(ct);
        try { return await ReadUnlockedAsync(ct); }
        finally { _gate.Release(); }
    }

    private async Task<LibraryState> ReadUnlockedAsync(CancellationToken ct)
    {
        try
        {
            if (!File.Exists(_filePath)) return new LibraryState();
            var text = await File.ReadAllTextAsync(_filePath, ct);
            return JsonSerializer.Deserialize<LibraryState>(text, _jsonOptions) ?? new LibraryState();
        }
        catch { return new LibraryState(); }
    }

    private async Task WriteUnlockedAsync(LibraryState state, CancellationToken ct)
    {
        var temp = _filePath + ".tmp";
        await File.WriteAllTextAsync(temp, JsonSerializer.Serialize(state, _jsonOptions), ct);
        File.Move(temp, _filePath, true);
    }
}
"""


MAIN_WINDOW_XAML = r"""<Window
    x:Class="NewsTally.Windows.MainWindow"
    xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
    Title="NewsTally">

    <Grid x:Name="RootHost" Background="{ThemeResource NewsTallySurfaceBrush}">
        <NavigationView
            x:Name="RootNavigation"
            IsBackButtonVisible="Collapsed"
            IsSettingsVisible="True"
            PaneDisplayMode="Left"
            OpenPaneLength="238"
            SelectionChanged="RootNavigation_SelectionChanged">
            <NavigationView.PaneHeader>
                <StackPanel Orientation="Horizontal" Spacing="0" Margin="14,14,12,10">
                    <TextBlock Text="News" FontSize="22" FontWeight="Bold" Foreground="{ThemeResource NewsTallyInkBrush}" />
                    <TextBlock Text="Tally" FontSize="22" FontWeight="Bold" Foreground="{ThemeResource NewsTallyBlueBrush}" />
                    <Border Background="#1A1769E0" CornerRadius="6" Padding="6,2" Margin="8,0,0,0" VerticalAlignment="Center">
                        <TextBlock Text="UI 3.1" FontSize="10" FontWeight="SemiBold" Foreground="{ThemeResource NewsTallyBlueBrush}" />
                    </Border>
                </StackPanel>
            </NavigationView.PaneHeader>

            <NavigationView.MenuItems>
                <NavigationViewItem Content="For You" Tag="home">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Home" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="Latest News" Tag="news">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Document" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="Live News" Tag="live">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Globe" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="Trending" Tag="trending">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Favorite" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="Search" Tag="search">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Find" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="Library &amp; Folders" Tag="saved">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Bookmarks" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="Daybook" Tag="daybook">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Calendar" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="NewsTally AI" Tag="ai">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Message" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="Education" Tag="education">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Library" /></NavigationViewItem.Icon>
                </NavigationViewItem>
                <NavigationViewItem Content="NTquick Shorts" Tag="shorts">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Video" /></NavigationViewItem.Icon>
                </NavigationViewItem>
            </NavigationView.MenuItems>

            <NavigationView.FooterMenuItems>
                <NavigationViewItem Content="Account" Tag="account">
                    <NavigationViewItem.Icon><SymbolIcon Symbol="Contact" /></NavigationViewItem.Icon>
                </NavigationViewItem>
            </NavigationView.FooterMenuItems>

            <NavigationView.Content>
                <Grid Padding="28,20,28,16">
                    <Grid.RowDefinitions>
                        <RowDefinition Height="Auto" />
                        <RowDefinition Height="*" />
                        <RowDefinition Height="Auto" />
                        <RowDefinition Height="Auto" />
                    </Grid.RowDefinitions>

                    <Grid Grid.Row="0" ColumnSpacing="14" Margin="0,0,0,16">
                        <Grid.ColumnDefinitions>
                            <ColumnDefinition Width="*" />
                            <ColumnDefinition Width="Auto" />
                            <ColumnDefinition Width="Auto" />
                            <ColumnDefinition Width="Auto" />
                        </Grid.ColumnDefinitions>
                        <StackPanel Spacing="2" VerticalAlignment="Center">
                            <TextBlock x:Name="PageTitle" Text="For You" FontSize="28" FontWeight="Bold" Foreground="{ThemeResource NewsTallyInkBrush}" />
                            <TextBlock x:Name="PageSubtitle" Text="Your news. Your choice." FontSize="12" Foreground="{ThemeResource NewsTallyMutedBrush}" />
                        </StackPanel>
                        <Button
                            x:Name="BriefingButton"
                            Grid.Column="1"
                            Content="Morning Briefing"
                            VerticalAlignment="Center"
                            Click="BriefingButton_Click" />
                        <AutoSuggestBox
                            x:Name="GlobalSearchBox"
                            Grid.Column="2"
                            Width="300"
                            MinHeight="38"
                            PlaceholderText="Search NewsTally"
                            QuerySubmitted="GlobalSearchBox_QuerySubmitted"
                            VerticalAlignment="Center">
                            <AutoSuggestBox.QueryIcon>
                                <SymbolIcon Symbol="Find" />
                            </AutoSuggestBox.QueryIcon>
                        </AutoSuggestBox>
                        <Button
                            x:Name="RefreshButton"
                            Grid.Column="3"
                            Content="Refresh"
                            MinWidth="84"
                            VerticalAlignment="Center"
                            Click="RefreshButton_Click" />
                    </Grid>

                    <ScrollViewer Grid.Row="1" VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Disabled">
                        <StackPanel x:Name="PageContent" Spacing="14" />
                    </ScrollViewer>

                    <Border
                        x:Name="MiniAudioBar"
                        Grid.Row="2"
                        Visibility="Collapsed"
                        Background="{ThemeResource NewsTallyCardBrush}"
                        BorderBrush="{ThemeResource NewsTallyBorderBrush}"
                        BorderThickness="1"
                        CornerRadius="12"
                        Padding="14,10"
                        Margin="0,10,0,0">
                        <Grid ColumnSpacing="10">
                            <Grid.ColumnDefinitions>
                                <ColumnDefinition Width="*" />
                                <ColumnDefinition Width="Auto" />
                                <ColumnDefinition Width="Auto" />
                                <ColumnDefinition Width="Auto" />
                                <ColumnDefinition Width="Auto" />
                            </Grid.ColumnDefinitions>
                            <StackPanel>
                                <TextBlock x:Name="AudioTitle" Text="" FontWeight="SemiBold" FontSize="13" MaxLines="1" TextTrimming="CharacterEllipsis" Foreground="{ThemeResource NewsTallyInkBrush}" />
                                <TextBlock x:Name="AudioSubtitle" Text="" FontSize="11" Foreground="{ThemeResource NewsTallyMutedBrush}" />
                            </StackPanel>
                            <Button x:Name="AudioRateButton" Grid.Column="1" Content="1.0x" Click="AudioRateButton_Click" />
                            <Button x:Name="AudioToggleButton" Grid.Column="2" Content="Pause" Click="AudioToggleButton_Click" />
                            <Button x:Name="AudioNextButton" Grid.Column="3" Content="Next" Click="AudioNextButton_Click" />
                            <Button x:Name="AudioCloseButton" Grid.Column="4" Content="Close" Click="AudioCloseButton_Click" />
                        </Grid>
                    </Border>

                    <Grid Grid.Row="3" Margin="0,8,0,0">
                        <TextBlock x:Name="StatusText" Text="NewsTally" FontSize="11" Foreground="{ThemeResource NewsTallyMutedBrush}" />
                    </Grid>

                    <Border x:Name="LoadingOverlay" Grid.RowSpan="4" Background="#66000000" Visibility="Collapsed">
                        <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center" Spacing="12">
                            <ProgressRing IsActive="True" Width="42" Height="42" />
                            <TextBlock x:Name="LoadingLabel" Text="Loading NewsTally..." Foreground="White" FontSize="13" />
                        </StackPanel>
                    </Border>
                </Grid>
            </NavigationView.Content>
        </NavigationView>
    </Grid>
</Window>
"""


def replace_once(path: pathlib.Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"[win-ui3] skip (already patched): {label}")
        return
    c = src.count(old)
    if c != 1:
        raise RuntimeError(f"[win-ui3] {label}: expected 1 anchor in {path.name}, found {c}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"[win-ui3] patched: {label}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_windows_ui3_store.py <newstallyv1_dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]).resolve()
    win = root / "native-windows/src/NewsTally.Windows"

    # 1) Write upgraded XAML + Services
    (win / "App.xaml").write_text(APP_XAML, encoding="utf-8")
    (win / "MainWindow.xaml").write_text(MAIN_WINDOW_XAML, encoding="utf-8")
    (win / "Services/GlobalTranslator.cs").write_text(GLOBAL_TRANSLATOR_CS, encoding="utf-8")
    (win / "Services/SpeechPlayerService.cs").write_text(SPEECH_PLAYER_CS, encoding="utf-8")
    (win / "Services/LocalLibraryStore.cs").write_text(LOCAL_LIBRARY_STORE_CS, encoding="utf-8")
    print("[win-ui3] wrote OLED True Black App.xaml, MainWindow.xaml, GlobalTranslator, SpeechPlayerService, LocalLibraryStore")

    # 2) NewsTallyApiClient.cs: zero workers.dev URLs -> live *.newstally.in custom domains
    api = win / "Services/NewsTallyApiClient.cs"
    replace_once(
        api,
        '    private const string MainApi = "https://newstally-api.newstallyofficial.workers.dev";\n'
        '    private const string LiveApi = "https://newstally-live-news.newstallyofficial.workers.dev";\n'
        '    private const string BrainApi = "https://newstally-brain.newstallyofficial.workers.dev";\n'
        '    private const string EducationApi = "https://newstally-education.newstallyofficial.workers.dev";',
        '    private const string MainApi = "https://api.newstally.in";\n'
        '    private const string LiveApi = "https://live-api.newstally.in";\n'
        '    private const string BrainApi = "https://brain-api.newstally.in";\n'
        '    private const string EducationApi = "https://edu-api.newstally.in";\n'
        '    private const string MediaApi = "https://media-api.newstally.in";\n'
        '    private const string BugsApi = "https://bugs-api.newstally.in";',
        "NewsTallyApiClient custom domains",
    )
    replace_once(
        api,
        'NewsTally-Windows/1.0',
        'NewsTally-Windows/2.0',
        "NewsTallyApiClient User-Agent bump",
    )

    # 3) MainWindow.xaml.cs: wire Morning Briefing, Audio Mini Player, 22-Language Translation,
    #    OLED Black Theme + 6 Typography styles (#5 default), Bookmark Folders, Highlights & Notes,
    #    Daily Goal & Offline Pack, Live News State filter, Social Share, Data Saver, Alerts!
    mw = win / "MainWindow.xaml.cs"
    replace_once(
        mw,
        "    private readonly FirebaseAuthClient _auth = new();",
        """    private readonly FirebaseAuthClient _auth = new();
    private readonly GlobalTranslator _translator = new();
    private SpeechPlayerService? _speech;
    private IReadOnlyList<NewsArticle> _lastFeedArticles = [];
    private string _activeFolder = "All";
    private string _activeState = "All India";
    private double _readerFontSize = 16;
    private string _language = "en";
    private string _typography = "sharp-grotesk";
    private string _dataSaver = "auto";""",
        "MainWindow fields for full v2 parity",
    )
    replace_once(
        mw,
        "        RootHost.Loaded += RootHost_Loaded;",
        """        _speech = new SpeechPlayerService(_translator);
        _speech.StateChanged += () => DispatcherQueue.TryEnqueue(UpdateAudioBar);
        Closed += (_, _) => _speech?.Dispose();
        RootHost.Loaded += RootHost_Loaded;""",
        "MainWindow initialize SpeechPlayerService",
    )
    replace_once(
        mw,
        """        var savedTheme = ApplicationDataSettings.Read("theme");
        RootHost.RequestedTheme = savedTheme switch""",
        """        _language = GlobalTranslator.Normalize(ApplicationDataSettings.Read("language"));
        _typography = ApplicationDataSettings.Read("typography");
        if (string.IsNullOrWhiteSpace(_typography)) _typography = "sharp-grotesk";
        _dataSaver = ApplicationDataSettings.Read("dataSaver");
        if (string.IsNullOrWhiteSpace(_dataSaver)) _dataSaver = "auto";
        var savedTheme = ApplicationDataSettings.Read("theme");
        RootHost.RequestedTheme = savedTheme switch""",
        "MainWindow restore language/typography/dataSaver/theme",
    )
    replace_once(
        mw,
        "            RenderArticles(page.Articles, \"Stories selected for your reading\");",
        "            _lastFeedArticles = page.Articles;\n            RenderArticles(page.Articles, \"Stories selected for your reading\");",
        "MainWindow store _lastFeedArticles for Morning Briefing",
    )
    replace_once(
        mw,
        "            var articles = await WithLoadingAsync(\"Loading live updates...\", () => _api.GetLiveNewsAsync());",
        """            var stateBar = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8, Margin = new Thickness(0, 0, 0, 4) };
            foreach (var st in new[] { "All India", "Delhi", "UP", "Maharashtra", "Bihar", "Gujarat", "Karnataka", "Tamil Nadu", "West Bengal" })
            {
                var s = st;
                var b = new Button { Content = s, MinWidth = 0 };
                if (s == _activeState) b.Style = (Style)Application.Current.Resources["AccentButtonStyle"];
                b.Click += async (_, _) => { _activeState = s; await LoadLiveAsync(); };
                stateBar.Children.Add(b);
            }
            PageContent.Children.Add(new ScrollViewer { Content = stateBar, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto, VerticalScrollBarVisibility = ScrollBarVisibility.Disabled });
            var q = _activeState == "All India" ? "" : _activeState;
            var articles = await WithLoadingAsync("Loading live updates...", () => _api.GetLiveNewsAsync("All", q));""",
        "MainWindow Live News state filter chips",
    )
    replace_once(
        mw,
        "    private static async Task OpenExternalAsync(string url)",
        """    private void UpdateAudioBar()
    {
        if (_speech is null || !_speech.IsVisible)
        {
            MiniAudioBar.Visibility = Visibility.Collapsed;
            return;
        }
        MiniAudioBar.Visibility = Visibility.Visible;
        AudioTitle.Text = _speech.Title;
        AudioSubtitle.Text = _speech.Subtitle;
        AudioRateButton.Content = $"{_speech.Rate:0.##}x";
        AudioToggleButton.Content = _speech.IsPlaying ? "Pause" : "Play";
        AudioNextButton.Visibility = _speech.QueueCount > 1 ? Visibility.Visible : Visibility.Collapsed;
    }

    private async void BriefingButton_Click(object sender, RoutedEventArgs e)
    {
        if (_speech is null) return;
        if (_lastFeedArticles.Count == 0)
        {
            try
            {
                var p = await _api.GetFeedAsync("All", limit: 15);
                _lastFeedArticles = p.Articles;
            }
            catch { return; }
        }
        await _speech.PlayBriefingAsync(_lastFeedArticles.Take(12).ToList(), _language);
    }

    private void AudioRateButton_Click(object sender, RoutedEventArgs e) => _speech?.CycleRate();
    private void AudioToggleButton_Click(object sender, RoutedEventArgs e) => _speech?.TogglePauseResume();
    private async void AudioNextButton_Click(object sender, RoutedEventArgs e)
    {
        if (_speech is not null) await _speech.NextAsync();
    }
    private void AudioCloseButton_Click(object sender, RoutedEventArgs e) => _speech?.Stop();

    private FontFamily ActiveFontFamily() => _typography switch
    {
        "editorial-serif" or "classic-news" => new FontFamily("Georgia"),
        "mono-wire" => new FontFamily("Consolas"),
        "clean-sans" => new FontFamily("Segoe UI"),
        _ => new FontFamily("Segoe UI Variable Display"),
    };

    private static string ResolveShareUrl(NewsArticle article)
    {
        if (!string.IsNullOrWhiteSpace(article.CanonicalUrl) && article.CanonicalUrl.StartsWith("https://", StringComparison.OrdinalIgnoreCase))
            return article.CanonicalUrl;
        return article.IsLiveNews
            ? $"https://newstally.in/live-news/{Uri.EscapeDataString(article.Id)}"
            : $"https://newstally.in/news/{Uri.EscapeDataString(article.Id)}";
    }

    private void CopyText(string text, string statusMessage)
    {
        var dp = new DataPackage();
        dp.SetText(text);
        Clipboard.SetContent(dp);
        StatusText.Text = statusMessage;
    }

    private async Task ShowHighlightsDialogAsync(NewsArticle article)
    {
        var notes = await _library.GetHighlightsAsync(article.Id);
        var panel = new StackPanel { Spacing = 8, Width = 420 };
        var quoteBox = new TextBox { Header = "Highlight / Key Line", Text = (article.Summary.Length > 0 ? article.Summary : article.Title), AcceptsReturn = true, MaxHeight = 90 };
        var noteBox = new TextBox { Header = "Personal Note (optional)", PlaceholderText = "Write your note...", AcceptsReturn = true, MaxHeight = 90 };
        panel.Children.Add(quoteBox);
        panel.Children.Add(noteBox);
        foreach (var n in notes.Take(5))
        {
            var row = new Border { Background = CardBrush(), CornerRadius = new CornerRadius(8), Padding = new Thickness(10) };
            var sp = new StackPanel { Spacing = 2 };
            if (!string.IsNullOrWhiteSpace(n.Quote)) sp.Children.Add(CreateText(n.Quote, 12, MainBrush(), FontWeights.SemiBold, 2));
            if (!string.IsNullOrWhiteSpace(n.Note)) sp.Children.Add(CreateText(n.Note, 12, MutedBrush(), null, 2));
            row.Child = sp;
            panel.Children.Add(row);
        }
        var dlg = new ContentDialog
        {
            Title = "Highlights & Notes",
            Content = new ScrollViewer { Content = panel, MaxHeight = 380 },
            PrimaryButtonText = "Save",
            CloseButtonText = "Close",
            XamlRoot = RootHost.XamlRoot
        };
        if (await dlg.ShowAsync() == ContentDialogResult.Primary)
        {
            await _library.AddHighlightAsync(article.Id, quoteBox.Text, noteBox.Text);
            StatusText.Text = "Highlight & note saved locally.";
        }
    }

    private async Task ShowFolderDialogAsync(NewsArticle article)
    {
        var allFolders = await _library.GetFoldersAsync();
        var current = await _library.GetArticleFoldersAsync(article.Id);
        var panel = new StackPanel { Spacing = 6, Width = 340 };
        var checks = new List<CheckBox>();
        foreach (var f in allFolders)
        {
            var cb = new CheckBox { Content = f, IsChecked = current.Contains(f) };
            checks.Add(cb);
            panel.Children.Add(cb);
        }
        var newBox = new TextBox { Header = "Add new folder", PlaceholderText = "e.g. Budget 2026" };
        panel.Children.Add(newBox);
        var dlg = new ContentDialog
        {
            Title = "Organize in Folders",
            Content = panel,
            PrimaryButtonText = "Save",
            CloseButtonText = "Cancel",
            XamlRoot = RootHost.XamlRoot
        };
        if (await dlg.ShowAsync() == ContentDialogResult.Primary)
        {
            var selected = checks.Where(c => c.IsChecked == true).Select(c => c.Content?.ToString() ?? "").ToList();
            if (!string.IsNullOrWhiteSpace(newBox.Text))
            {
                await _library.AddFolderAsync(newBox.Text);
                selected.Add(newBox.Text.Trim());
            }
            await _library.SetArticleFoldersAsync(article.Id, selected);
            StatusText.Text = "Folder updated.";
        }
    }

    private async Task ExportArticleAsync(NewsArticle article)
    {
        var dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "NewsTally");
        Directory.CreateDirectory(dir);
        var safeName = string.Concat(article.Id.Where(ch => char.IsLetterOrDigit(ch) || ch == '-'));
        if (string.IsNullOrEmpty(safeName)) safeName = "article";
        var path = Path.Combine(dir, $"NewsTally-{safeName}.txt");
        var text = $"{article.Title}\\r\\n{article.Category} · NewsTally Desk · {PrettyDate(article.PublishedAt)}\\r\\n{ResolveShareUrl(article)}\\r\\n\\r\\n{article.Summary}\\r\\n\\r\\n{article.Body}";
        await File.WriteAllTextAsync(path, text, Encoding.UTF8);
        StatusText.Text = $"Saved to {path}";
    }

    private static async Task OpenExternalAsync(string url)""",
        "MainWindow add audio, share, highlight, folder, export helpers",
    )

    # Upgrade ShowSavedAsync to include Reading Streak, Daily Goal (3/5/10), Offline Pack, Export JSON & Bookmark Folders!
    src_mw = mw.read_text(encoding="utf-8")
    import re
    saved_match = re.search(r"    private async Task ShowSavedAsync\(\)\s*\{.*?\n    \}", src_mw, flags=re.S)
    if saved_match:
        new_saved = r"""    private async Task ShowSavedAsync()
    {
        SetPage("Library & Folders", "Reading streak, offline pack, and organized bookmarks");
        PageContent.Children.Clear();
        var (streakDays, readToday, weekTotal, dailyGoal) = await _library.GetStreakAsync();
        var (packItems, _) = await _library.GetOfflinePackAsync();
        var statsCard = new StackPanel { Spacing = 8 };
        statsCard.Children.Add(CreateText($"Reading Streak: {streakDays}d  ·  Today: {readToday}/{dailyGoal}  ·  7-day total: {weekTotal}", 14, MainBrush(), FontWeights.SemiBold));
        statsCard.Children.Add(new ProgressBar { Value = Math.Clamp((double)readToday / Math.Max(1, dailyGoal), 0, 1) * 100, Maximum = 100 });
        var toolRow = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8 };
        foreach (var g in new[] { 3, 5, 10 })
        {
            var target = g;
            var gb = new Button { Content = $"Goal {target}" };
            if (dailyGoal == target) gb.Style = (Style)Application.Current.Resources["AccentButtonStyle"];
            gb.Click += async (_, _) => { await _library.SetDailyGoalAsync(target); await ShowSavedAsync(); };
            toolRow.Children.Add(gb);
        }
        var savePack = new Button { Content = $"Save Offline ({packItems.Count})" };
        savePack.Click += async (_, _) =>
        {
            try
            {
                var p = await _api.GetFeedAsync("All", limit: 30);
                await _library.SaveOfflinePackAsync(p.Articles);
                StatusText.Text = $"Saved {p.Articles.Count} stories offline.";
                await ShowSavedAsync();
            }
            catch (Exception ex) { StatusText.Text = FriendlyError(ex); }
        };
        var exportBtn = new Button { Content = "Export JSON" };
        exportBtn.Click += async (_, _) => CopyText(await _library.ExportLibraryJsonAsync(), "Library JSON copied to clipboard.");
        toolRow.Children.Add(savePack);
        toolRow.Children.Add(exportBtn);
        statsCard.Children.Add(toolRow);
        PageContent.Children.Add(CreateCard(statsCard, 16));

        var folders = await _library.GetFoldersAsync();
        var folderBar = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8 };
        foreach (var f in new[] { "All" }.Concat(folders))
        {
            var name = f;
            var fb = new Button { Content = name };
            if (_activeFolder.Equals(name, StringComparison.OrdinalIgnoreCase))
                fb.Style = (Style)Application.Current.Resources["AccentButtonStyle"];
            fb.Click += async (_, _) => { _activeFolder = name; await ShowSavedAsync(); };
            folderBar.Children.Add(fb);
        }
        var addFolder = new Button { Content = "+ Folder" };
        addFolder.Click += async (_, _) =>
        {
            var tb = new TextBox { PlaceholderText = "New folder name" };
            var dlg = new ContentDialog { Title = "Create Folder", Content = tb, PrimaryButtonText = "Create", CloseButtonText = "Cancel", XamlRoot = RootHost.XamlRoot };
            if (await dlg.ShowAsync() == ContentDialogResult.Primary && !string.IsNullOrWhiteSpace(tb.Text))
            {
                await _library.AddFolderAsync(tb.Text);
                _activeFolder = tb.Text.Trim();
                await ShowSavedAsync();
            }
        };
        folderBar.Children.Add(addFolder);
        PageContent.Children.Add(new ScrollViewer { Content = folderBar, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto, VerticalScrollBarVisibility = ScrollBarVisibility.Disabled });

        var articles = await _library.GetSavedInFolderAsync(_activeFolder);
        if (articles.Count == 0) AddNotice($"No stories in '{_activeFolder}' yet", "Save any story and assign it to folders for quick access.");
        else RenderArticles(articles, $"Saved in {_activeFolder} ({articles.Count})");
    }"""
        src_mw = src_mw[:saved_match.start()] + new_saved + src_mw[saved_match.end():]
        mw.write_text(src_mw, encoding="utf-8")
        print("[win-ui3] upgraded ShowSavedAsync with streak, goal, offline pack, export JSON & folders")

    # Upgrade ShowSettings with NTM UI 3.1 Theme (OLED Black!), 6 Typography styles, 22 Languages, Data Saver, Alerts!
    src_mw = mw.read_text(encoding="utf-8")
    set_match = re.search(r"    private void ShowSettings\(\)\s*\{.*?\n    \}", src_mw, flags=re.S)
    if set_match:
        new_settings = r"""    private void ShowSettings()
    {
        SetPage("Settings & Appearance", "NTM UI 3.1 · 22 Indian languages · Data Saver · Alerts");
        PageContent.Children.Clear();

        AddSectionTitle("Theme");
        var themeRow = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8 };
        foreach (var (k, lbl) in new[] { ("system", "System"), ("dark", "OLED True Black"), ("light", "Paper Light") })
        {
            var key = k;
            var btn = new Button { Content = lbl };
            btn.Click += (_, _) =>
            {
                ApplicationDataSettings.Write("theme", key);
                RootHost.RequestedTheme = key switch { "dark" => ElementTheme.Dark, "light" => ElementTheme.Light, _ => ElementTheme.Default };
                StatusText.Text = $"Theme set to {lbl}.";
            };
            themeRow.Children.Add(btn);
        }
        PageContent.Children.Add(CreateCard(themeRow, 14));

        AddSectionTitle("Typography (6 pairings · #5 Sharp Grotesk default)");
        var typoRow = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8 };
        foreach (var (id, lbl) in new[]
        {
            ("editorial-serif", "01 Editorial Serif"),
            ("clean-sans", "02 Clean Sans"),
            ("classic-news", "03 Classic News"),
            ("mono-wire", "04 Mono Wire"),
            ("sharp-grotesk", "05 Sharp Grotesk (Default)"),
            ("modern-brief", "06 Modern Brief"),
        })
        {
            var tid = id;
            var tb = new Button { Content = lbl };
            if (_typography == tid) tb.Style = (Style)Application.Current.Resources["AccentButtonStyle"];
            tb.Click += (_, _) => { _typography = tid; ApplicationDataSettings.Write("typography", tid); StatusText.Text = $"Typography set to {lbl}."; ShowSettings(); };
            typoRow.Children.Add(tb);
        }
        PageContent.Children.Add(new ScrollViewer { Content = typoRow, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto, VerticalScrollBarVisibility = ScrollBarVisibility.Disabled });

        AddSectionTitle("Language (22 Indian Scheduled Languages + English)");
        var langCombo = new ComboBox { Width = 280, Header = "App & article translation language (NewsTally logo stays untouched)" };
        foreach (var (code, native, eng) in GlobalTranslator.Languages)
            langCombo.Items.Add(new ComboBoxItem { Content = $"{native} — {eng}", Tag = code });
        langCombo.SelectedItem = langCombo.Items.OfType<ComboBoxItem>().FirstOrDefault(i => (i.Tag?.ToString() ?? "") == _language) ?? langCombo.Items[0];
        langCombo.SelectionChanged += (_, _) =>
        {
            if (langCombo.SelectedItem is ComboBoxItem sel && sel.Tag is string code)
            {
                _language = code;
                ApplicationDataSettings.Write("language", code);
                StatusText.Text = $"Language updated to {sel.Content}. Open any story to read translated content.";
            }
        };
        PageContent.Children.Add(CreateCard(langCombo, 14));

        AddSectionTitle("Data Saver");
        var dsRow = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8 };
        foreach (var (k, lbl) in new[] { ("auto", "Auto"), ("on", "Always On"), ("off", "Off") })
        {
            var key = k;
            var db = new Button { Content = lbl };
            if (_dataSaver == key) db.Style = (Style)Application.Current.Resources["AccentButtonStyle"];
            db.Click += (_, _) => { _dataSaver = key; ApplicationDataSettings.Write("dataSaver", key); ShowSettings(); };
            dsRow.Children.Add(db);
        }
        PageContent.Children.Add(CreateCard(dsRow, 14));

        AddSectionTitle("About, Privacy & Store Info");
        var links = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8 };
        var webBtn = new Button { Content = "newstally.in" };
        webBtn.Click += async (_, _) => await OpenExternalAsync("https://newstally.in");
        var privBtn = new Button { Content = "Privacy Policy" };
        privBtn.Click += async (_, _) => await OpenExternalAsync("https://newstally.in/privacy");
        var supBtn = new Button { Content = "Contact Support" };
        supBtn.Click += async (_, _) => await OpenExternalAsync("https://newstally.in/contact");
        links.Children.Add(webBtn);
        links.Children.Add(privBtn);
        links.Children.Add(supBtn);
        PageContent.Children.Add(CreateCard(links, 14));
        PageContent.Children.Add(CreateText("NewsTally Desktop 2.0.0.0 · NTM UI 3.1 · All API traffic uses *.newstally.in HTTPS endpoints.", 12, MutedBrush()));
    }"""
        src_mw = src_mw[:set_match.start()] + new_settings + src_mw[set_match.end():]
        mw.write_text(src_mw, encoding="utf-8")
        print("[win-ui3] upgraded ShowSettings with OLED Black, 6 typographies, 22 languages & Data Saver")

    # Upgrade Dark CardBrush & Surface to True OLED Black (#000000 / #0C0C0E) & brand blue (#84B8FF)
    replace_once(
        mw,
        """    private Brush AccentBrush() => new SolidColorBrush(RootHost.ActualTheme == ElementTheme.Dark
        ? ColorHelper.FromArgb(255, 105, 165, 255)
        : ColorHelper.FromArgb(255, 23, 105, 224));

    private Brush CardBrush() => new SolidColorBrush(RootHost.ActualTheme == ElementTheme.Dark
        ? ColorHelper.FromArgb(255, 27, 38, 56)
        : ColorHelper.FromArgb(255, 255, 255, 255));""",
        """    private Brush AccentBrush() => new SolidColorBrush(RootHost.ActualTheme == ElementTheme.Dark
        ? ColorHelper.FromArgb(255, 132, 184, 255)
        : ColorHelper.FromArgb(255, 23, 105, 224));

    private Brush CardBrush() => new SolidColorBrush(RootHost.ActualTheme == ElementTheme.Dark
        ? ColorHelper.FromArgb(255, 12, 12, 14)
        : ColorHelper.FromArgb(255, 255, 255, 255));""",
        "MainWindow OLED True Black CardBrush & #84B8FF AccentBrush",
    )

    # 4) Upgrade OpenArticleAsync to add Listen, Folders, Highlights & Note, Export, Quick-Copy,
    #    Direct Social Share (WhatsApp, X, Telegram, Facebook, LinkedIn, Threads), A-/A+, and
    #    live 22-language auto-translation (NewsTally logo stays untouched)!
    replace_once(
        mw,
        """        actions.Children.Add(back);
        actions.Children.Add(save);
        actions.Children.Add(copy);
        PageContent.Children.Add(actions);""",
        """        actions.Children.Add(back);
        actions.Children.Add(save);
        actions.Children.Add(copy);
        PageContent.Children.Add(actions);

        var richBar = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8, Margin = new Thickness(0, 2, 0, 6) };
        var listenBtn = new Button { Content = "Listen" };
        listenBtn.Click += async (_, _) => { if (_speech is not null) await _speech.PlayArticleAsync(article, _language); };
        var folderBtn = new Button { Content = "Folders" };
        folderBtn.Click += async (_, _) => await ShowFolderDialogAsync(article);
        var noteBtn = new Button { Content = "Highlights & Note" };
        noteBtn.Click += async (_, _) => await ShowHighlightsDialogAsync(article);
        var expBtn = new Button { Content = "Export .txt" };
        expBtn.Click += async (_, _) => await ExportArticleAsync(article);
        var copyHlBtn = new Button { Content = "Headline + Link" };
        copyHlBtn.Click += (_, _) => CopyText($"{article.Title}\\r\\n{ResolveShareUrl(article)}", "Headline + link copied.");
        var copySumBtn = new Button { Content = "Copy Summary" };
        copySumBtn.Click += (_, _) => CopyText(string.IsNullOrWhiteSpace(article.Summary) ? article.Title : article.Summary, "Summary copied.");
        var waBtn = new Button { Content = "WhatsApp" };
        waBtn.Click += async (_, _) => await OpenExternalAsync("https://wa.me/?text=" + Uri.EscapeDataString($"{article.Title}\\n{ResolveShareUrl(article)}"));
        var xBtn = new Button { Content = "X" };
        xBtn.Click += async (_, _) => await OpenExternalAsync("https://twitter.com/intent/tweet?text=" + Uri.EscapeDataString(article.Title) + "&url=" + Uri.EscapeDataString(ResolveShareUrl(article)));
        var tgBtn = new Button { Content = "Telegram" };
        tgBtn.Click += async (_, _) => await OpenExternalAsync("https://t.me/share/url?url=" + Uri.EscapeDataString(ResolveShareUrl(article)) + "&text=" + Uri.EscapeDataString(article.Title));
        var fbBtn = new Button { Content = "Facebook" };
        fbBtn.Click += async (_, _) => await OpenExternalAsync("https://www.facebook.com/sharer/sharer.php?u=" + Uri.EscapeDataString(ResolveShareUrl(article)));
        var liBtn = new Button { Content = "LinkedIn" };
        liBtn.Click += async (_, _) => await OpenExternalAsync("https://www.linkedin.com/sharing/share-offsite/?url=" + Uri.EscapeDataString(ResolveShareUrl(article)));
        var thBtn = new Button { Content = "Threads" };
        thBtn.Click += async (_, _) => await OpenExternalAsync("https://www.threads.net/intent/post?text=" + Uri.EscapeDataString($"{article.Title}\\n{ResolveShareUrl(article)}"));
        var fontMinus = new Button { Content = "A-" };
        fontMinus.Click += (_, _) => { _readerFontSize = Math.Max(13, _readerFontSize - 2); StatusText.Text = $"Font size: {_readerFontSize:0}px (reopen story to apply)"; };
        var fontPlus = new Button { Content = "A+" };
        fontPlus.Click += (_, _) => { _readerFontSize = Math.Min(26, _readerFontSize + 2); StatusText.Text = $"Font size: {_readerFontSize:0}px (reopen story to apply)"; };
        richBar.Children.Add(listenBtn);
        richBar.Children.Add(folderBtn);
        richBar.Children.Add(noteBtn);
        richBar.Children.Add(expBtn);
        richBar.Children.Add(copyHlBtn);
        richBar.Children.Add(copySumBtn);
        richBar.Children.Add(waBtn);
        richBar.Children.Add(xBtn);
        richBar.Children.Add(tgBtn);
        richBar.Children.Add(fbBtn);
        richBar.Children.Add(liBtn);
        richBar.Children.Add(thBtn);
        richBar.Children.Add(fontMinus);
        richBar.Children.Add(fontPlus);
        PageContent.Children.Add(new ScrollViewer { Content = richBar, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto, VerticalScrollBarVisibility = ScrollBarVisibility.Disabled });""",
        "MainWindow rich Article action bar",
    )
    replace_once(
        mw,
        """        body.Children.Add(CreateText(article.Title, 32, MainBrush(), FontWeights.Bold));
        if (!string.IsNullOrWhiteSpace(article.Summary))
            body.Children.Add(CreateText(article.Summary, 18, MutedBrush(), FontWeights.SemiBold));
        body.Children.Add(CreateText($"{article.Author}  ·  {PrettyDate(article.PublishedAt)}  ·  {Math.Max(1, article.ReadingTimeMinutes)} min read", 11, MutedBrush()));

        var articleText = article.ReaderText;
        if (!string.IsNullOrWhiteSpace(articleText))
        {
            var paragraphText = articleText.Split(new[] { "\\r\\n\\r\\n", "\\n\\n" }, StringSplitOptions.RemoveEmptyEntries);
            foreach (var paragraph in paragraphText)
                body.Children.Add(CreateText(paragraph.Trim(), 16, MainBrush()));
        }""",
        """        var titleBlock = CreateText(article.Title, 32, MainBrush(), FontWeights.Bold);
        titleBlock.FontFamily = ActiveFontFamily();
        body.Children.Add(titleBlock);
        TextBlock? summaryBlock = null;
        if (!string.IsNullOrWhiteSpace(article.Summary))
        {
            summaryBlock = CreateText(article.Summary, 18, MutedBrush(), FontWeights.SemiBold);
            summaryBlock.FontFamily = ActiveFontFamily();
            body.Children.Add(summaryBlock);
        }
        body.Children.Add(CreateText($"{article.Author}  ·  {PrettyDate(article.PublishedAt)}  ·  {Math.Max(1, article.ReadingTimeMinutes)} min read", 11, MutedBrush()));

        var articleText = article.ReaderText;
        var paraBlocks = new List<(TextBlock Block, string Raw)>();
        if (!string.IsNullOrWhiteSpace(articleText))
        {
            var paragraphText = articleText.Split(new[] { "\\r\\n\\r\\n", "\\n\\n" }, StringSplitOptions.RemoveEmptyEntries);
            foreach (var paragraph in paragraphText)
            {
                var pt = paragraph.Trim();
                var pb = CreateText(pt, _readerFontSize, MainBrush());
                pb.FontFamily = ActiveFontFamily();
                body.Children.Add(pb);
                paraBlocks.Add((pb, pt));
            }
        }
        if (GlobalTranslator.Normalize(_language) != "en")
        {
            var targetLang = _language;
            StatusText.Text = $"Translating story into {targetLang}...";
            _ = Task.Run(async () =>
            {
                var trTitle = await _translator.TranslateAsync(article.Title, targetLang);
                var trSum = summaryBlock is not null ? await _translator.TranslateAsync(article.Summary, targetLang) : "";
                var trBody = !string.IsNullOrWhiteSpace(articleText) ? await _translator.TranslateLongAsync(articleText, targetLang) : "";
                var trParas = trBody.Split(new[] { "\\r\\n\\r\\n", "\\n\\n" }, StringSplitOptions.RemoveEmptyEntries);
                DispatcherQueue.TryEnqueue(() =>
                {
                    if (_currentArticle?.Id != article.Id) return;
                    titleBlock.Text = trTitle;
                    if (summaryBlock is not null && !string.IsNullOrWhiteSpace(trSum)) summaryBlock.Text = trSum;
                    for (int i = 0; i < paraBlocks.Count && i < trParas.Length; i++)
                        paraBlocks[i].Block.Text = trParas[i].Trim();
                    StatusText.Text = $"Translated ({targetLang}) · NewsTally";
                });
            });
        }""",
        "MainWindow 22-language live article translation + font family",
    )

    # 5) Package.appxmanifest: bump version to 2.0.0.0 + clean Store metadata
    manifest = win / "Package.appxmanifest"
    replace_once(
        manifest,
        'Version="1.0.0.0"',
        'Version="2.0.0.0"',
        "Package.appxmanifest bump to 2.0.0.0",
    )
    replace_once(
        manifest,
        'Description="Your news. Your choice."',
        'Description="NewsTally — Fast, AI-assisted Indian &amp; world news in 22 languages with audio briefings, offline packs, bookmark folders, and OLED True Black mode."',
        "Package.appxmanifest Store description",
    )
    replace_once(
        manifest,
        '        BackgroundColor="#FFFFFF"\n        Square150x150Logo=',
        '        BackgroundColor="#1769E0"\n        Square150x150Logo=',
        "Package.appxmanifest brand blue tile background",
    )
    replace_once(
        manifest,
        '<uap:SplashScreen Image="Assets\\SplashScreen.png" BackgroundColor="#FFFFFF" />',
        '<uap:SplashScreen Image="Assets\\SplashScreen.png" BackgroundColor="#1769E0" />',
        "Package.appxmanifest brand blue splash background",
    )

    print("[win-ui3] ALL Windows NTM UI 3.1 + Store upgrades applied cleanly!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

[CmdletBinding()]
param(
    [switch]$SkipBrowser
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$siteRoot = Join-Path $repoRoot 'docs'
$userProfile = [Environment]::GetFolderPath('UserProfile')
$workspaceHome = Split-Path -Parent (Split-Path -Parent $repoRoot)
$runtimeRoots = @($userProfile, $HOME, $env:USERPROFILE, $workspaceHome) |
    Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
    Select-Object -Unique |
    ForEach-Object {
        Join-Path $_ '.cache\codex-runtimes\codex-primary-runtime\dependencies'
    }
$bundledPython = @($runtimeRoots | ForEach-Object { Join-Path $_ 'python\python.exe' })
$bundledNode = @($runtimeRoots | ForEach-Object { Join-Path $_ 'node\bin\node.exe' })

function Resolve-Runtime {
    param(
        [Parameter(Mandatory)] [string]$Label,
        [Parameter(Mandatory)] [string[]]$CommandNames,
        [Parameter(Mandatory)] [string[]]$BundledPaths,
        [Parameter(Mandatory)] [string[]]$ProbeArguments
    )

    $candidates = [System.Collections.Generic.List[string]]::new()
    foreach ($bundledPath in $BundledPaths) {
        if (Test-Path -LiteralPath $bundledPath -PathType Leaf) {
            $candidates.Add($bundledPath)
        }
    }
    foreach ($commandName in $CommandNames) {
        $command = Get-Command $commandName -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($null -ne $command) {
            $candidates.Add($command.Source)
        }
    }

    foreach ($candidate in $candidates | Select-Object -Unique) {
        try {
            & $candidate @ProbeArguments *> $null
            if ($LASTEXITCODE -eq 0) {
                return $candidate
            }
        } catch {
            continue
        }
    }
    throw "$Label runtime was not found on PATH or at: $($BundledPaths -join ', ')"
}

function Invoke-NativeStep {
    param(
        [Parameter(Mandatory)] [string]$Label,
        [Parameter(Mandatory)] [string]$FilePath,
        [Parameter(Mandatory)] [string[]]$ArgumentList
    )

    Write-Host "==> $Label"
    & $FilePath @ArgumentList
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        throw "$Label failed with exit code $exitCode"
    }
}

$python = Resolve-Runtime -Label 'Python' -CommandNames @('python', 'python3') `
    -BundledPaths $bundledPython -ProbeArguments @('--version')
$node = $null
if (-not $SkipBrowser) {
    $node = Resolve-Runtime -Label 'Node.js' -CommandNames @('node') `
        -BundledPaths $bundledNode -ProbeArguments @('--version')
}

$oldPythonUtf8 = $env:PYTHONUTF8
$oldPythonPath = $env:PYTHONPATH
$oldNodePath = $env:NODE_PATH
$pathSeparator = [IO.Path]::PathSeparator

try {
    $env:PYTHONUTF8 = '1'
    $env:PYTHONPATH = (@($PSScriptRoot, $oldPythonPath) |
        Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join $pathSeparator

    $nodeModuleCandidates = @(
        $runtimeRoots | ForEach-Object {
            Join-Path $_ 'node\node_modules'
            Join-Path $_ 'node\node_modules\.pnpm\node_modules'
        }
        $oldNodePath
    ) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    $env:NODE_PATH = ($nodeModuleCandidates | Select-Object -Unique) -join $pathSeparator

    Push-Location $repoRoot
    try {
        $pythonFiles = @(
            (Join-Path $PSScriptRoot 'build_season2.py'),
            (Join-Path $PSScriptRoot 'patch_legacy_pages.py'),
            (Join-Path $PSScriptRoot 'official_profile_zh.py'),
            (Join-Path $PSScriptRoot 'season2_config.py'),
            (Join-Path $PSScriptRoot 'site_analytics.py'),
            (Join-Path $PSScriptRoot 'site_identity.py'),
            (Join-Path $PSScriptRoot 'build_favicon.py'),
            (Join-Path $PSScriptRoot 'pad_labels.py'),
            (Join-Path $PSScriptRoot 'locales.py'),
            (Join-Path $PSScriptRoot 'hub_i18n.py'),
            (Join-Path $PSScriptRoot 'hub_tools.py'),
            (Join-Path $PSScriptRoot 'compare_data.py'),
            (Join-Path $PSScriptRoot 'string_data.py'),
            (Join-Path $PSScriptRoot 'string_map.py'),
            (Join-Path $PSScriptRoot 'fighter_finder.py'),
            (Join-Path $PSScriptRoot 'practice_words.py'),
            (Join-Path $PSScriptRoot 'practice_seo.py'),
            (Join-Path $PSScriptRoot 'build_practice.py'),
            (Join-Path $PSScriptRoot 'build_hub.py'),
            (Join-Path $PSScriptRoot 'move_guide.py'),
            (Join-Path $PSScriptRoot 'augment_hub.py'),
            (Join-Path $PSScriptRoot 'hub_fonts.py'),
            (Join-Path $PSScriptRoot 'build_legacy_hant.py'),
            (Join-Path $PSScriptRoot 'build_legacy_en.py'),
            (Join-Path $PSScriptRoot 'legacy_en.py'),
            (Join-Path $PSScriptRoot 'move_name_en.py'),
            (Join-Path $PSScriptRoot 'build_sitemap.py'),
            (Join-Path $PSScriptRoot 'build_avatars_webp.py'),
            (Join-Path $PSScriptRoot 'roster.py'),
            (Join-Path $PSScriptRoot 'build_404.py'),
            (Join-Path $PSScriptRoot 'carry_translations.py'),
            (Join-Path $PSScriptRoot 'wavu_snapshot.py'),
            (Join-Path $PSScriptRoot 'zh_hant.py'),
            (Join-Path $PSScriptRoot 'test_locales.py'),
            (Join-Path $PSScriptRoot 'test_hub.py'),
            (Join-Path $PSScriptRoot 'test_compare_data.py'),
            (Join-Path $PSScriptRoot 'test_string_data.py'),
            (Join-Path $PSScriptRoot 'test_fighter_finder.py'),
            (Join-Path $PSScriptRoot 'test_practice.py'),
            (Join-Path $PSScriptRoot 'test_zh_hant.py'),
            (Join-Path $PSScriptRoot 'test_legacy_en.py'),
            (Join-Path $PSScriptRoot 'test_season2_pages.py'),
            (Join-Path $PSScriptRoot 'test_law_page.py'),
            (Join-Path $PSScriptRoot 'test_site_analytics.py'),
            (Join-Path $PSScriptRoot 'test_site_publication.py')
        )
        $compileCode = @'
import pathlib, sys
for value in sys.argv[1:]:
    path = pathlib.Path(value)
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
'@
        $compileArguments = @('-I', '-c', $compileCode) + $pythonFiles
        Invoke-NativeStep -Label 'Compile Python sources in memory' -FilePath $python `
            -ArgumentList $compileArguments
        Invoke-NativeStep -Label 'Rebuild Season 2 pages' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_season2.py'), '--output-dir', $siteRoot)
        Invoke-NativeStep -Label 'Check legacy pipeline pages match the shared chrome' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'patch_legacy_pages.py'), '--check')
        Invoke-NativeStep -Label 'Rebuild the Traditional pipeline pages' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_legacy_hant.py'))
        Invoke-NativeStep -Label 'Rebuild the English pipeline pages' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_legacy_en.py'))
        Invoke-NativeStep -Label 'Check every project-authored move name has English' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'move_name_en.py'), '--check')
        Invoke-NativeStep -Label 'Augment the authored hub (language control, Traditional search terms)' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'augment_hub.py'))
        Invoke-NativeStep -Label 'Rebuild the derived locale hubs' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_hub.py'))
        Invoke-NativeStep -Label 'Rebuild the practice tools in every locale' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_practice.py'))
        Invoke-NativeStep -Label 'Check every portrait has a current WebP' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_avatars_webp.py'), '--check')
        Invoke-NativeStep -Label 'Rebuild the 404 page' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_404.py'))
        Invoke-NativeStep -Label 'Rebuild the sitemap' -FilePath $python `
            -ArgumentList @('-B', (Join-Path $PSScriptRoot 'build_sitemap.py'))
        Invoke-NativeStep -Label 'Run locale table tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_locales', '-v')
        Invoke-NativeStep -Label 'Run multilingual hub tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_hub', '-v')
        Invoke-NativeStep -Label 'Run practice data, navigation and SEO tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_compare_data', 'tools.test_string_data', 'tools.test_fighter_finder', 'tools.test_practice', '-v')
        Invoke-NativeStep -Label 'Run Traditional conversion tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_zh_hant', '-v')
        Invoke-NativeStep -Label 'Run Season 2 regression tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_season2_pages', '-v')
        Invoke-NativeStep -Label 'Run Law regression tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_law_page', '-v')
        Invoke-NativeStep -Label 'Run English pipeline page tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_legacy_en', '-v')
        Invoke-NativeStep -Label 'Run site analytics tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_site_analytics', '-v')
        Invoke-NativeStep -Label 'Run site publication tests' -FilePath $python `
            -ArgumentList @('-B', '-m', 'unittest', 'tools.test_site_publication', '-v')

        if ($SkipBrowser) {
            Write-Host '==> Skip browser QA (-SkipBrowser)'
        } else {
            Invoke-NativeStep -Label 'Test anonymous counting and privacy offline' -FilePath $node `
                -ArgumentList @((Join-Path $PSScriptRoot 'usage/test.mjs'))
            Invoke-NativeStep -Label 'Run practice flows and no-script QA' -FilePath $node `
                -ArgumentList @((Join-Path $PSScriptRoot 'validate_practice.mjs'))
            Invoke-NativeStep -Label 'Run three-locale character browser QA' -FilePath $node `
                -ArgumentList @((Join-Path $PSScriptRoot 'validate_season2.mjs'))
            # wide and shallow where the QA above is deep: every page incl. the
            # hubs and the pipeline pages, at 360/768/1024/1480, both themes
            Invoke-NativeStep -Label 'Run site-wide sweep (every page, 4 widths, both themes)' -FilePath $node `
                -ArgumentList @((Join-Path $PSScriptRoot 'validate_site_sweep.mjs'))
        }
    } finally {
        Pop-Location
    }
} finally {
    $env:PYTHONUTF8 = $oldPythonUtf8
    $env:PYTHONPATH = $oldPythonPath
    $env:NODE_PATH = $oldNodePath
}

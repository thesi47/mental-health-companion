# run_sprint4.ps1 - does the Sprint 4 frontend steps for you. Run it from the repo root:
#   powershell -ExecutionPolicy Bypass -File .\run_sprint4.ps1
# Run it again after each PR is merged: it works out by itself which step is next.
#
# It: checks your repo is clean, updates main, applies the next patch (FE-017, FE-018, FE-019),
# runs your tests, pushes the branch and opens the PR (if the GitHub CLI "gh" is installed;
# otherwise it prints the link). When all three are merged it also does the docs update.
# It never merges and never pushes main. A person (Shawon) must review and merge each PR.
# NOTE: written without being able to run PowerShell here, so watch the first run.

$ErrorActionPreference = "Stop"
$py = ".\.venv312\Scripts\python.exe"
$patchDir = "$HOME\Downloads\sprint4\lf"
$repoUrl = "https://github.com/thesi47/mental-health-companion"

function G { & git @args; if ($LASTEXITCODE -ne 0) { throw "git $($args -join ' ') failed" } }

$features = @(
  @{ Id = "FE-017"; Num = "0001"; Branch = "frontend/FE-017-chat-reply-history"; Title = "feat(frontend): show real bot reply and keep per-turn chat history (FE-017)" },
  @{ Id = "FE-018"; Num = "0002"; Branch = "frontend/FE-018-tip-cards";          Title = "feat(frontend): show coping tips as cards (FE-018)" },
  @{ Id = "FE-019"; Num = "0003"; Branch = "frontend/FE-019-quick-replies";      Title = "feat(frontend): add follow-up quick-reply buttons (FE-019)" }
)

if (-not (Test-Path ".git")) { throw "Run this from the repo root (the folder that contains .git)." }
if (-not (Test-Path $py)) { throw "Cannot find $py. Run from the repo root." }
foreach ($f in $features) {
  if (-not (Get-ChildItem "$patchDir\$($f.Num)-*.patch" -ErrorAction SilentlyContinue)) {
    throw "Patch $($f.Num) not found in $patchDir. Put the three lf patch files there first."
  }
}

$dirty = (& git status --porcelain --untracked-files=no)
if ($dirty) { throw "You have uncommitted changes. Commit or stash them first:`n$dirty" }

G fetch origin
G checkout main
G pull --ff-only

foreach ($f in $features) {
  $merged = (& git log main --oneline --grep=$($f.Id))
  if ($merged) { Write-Host "$($f.Id) is already merged. Skipping."; continue }

  $open = (& git ls-remote --heads origin $f.Branch)
  if ($open) {
    Write-Host ""
    Write-Host "$($f.Id): the branch is already pushed, so its PR is waiting for review and merge."
    Write-Host "Ask Shawon to review and squash-merge it: $repoUrl/pulls"
    Write-Host "Then run this script again."
    exit 0
  }

  Write-Host "=== $($f.Id) ==="
  G checkout -B $f.Branch main
  $patch = (Get-ChildItem "$patchDir\$($f.Num)-*.patch").FullName
  & git am $patch
  if ($LASTEXITCODE -ne 0) {
    & git am --abort
    G checkout main
    throw "git am failed for $($f.Id). The branch was left unchanged. Paste the message above to Claude."
  }
  G commit --amend --reset-author --no-edit

  & $py -m pytest tests/frontend -q
  if ($LASTEXITCODE -ne 0) {
    Write-Host "Tests failed for $($f.Id). Nothing was pushed. Paste the test output to Claude."
    exit 1
  }

  G push -u origin $f.Branch

  $gh = Get-Command gh -ErrorAction SilentlyContinue
  if ($gh) {
    & gh pr create --base main --head $f.Branch --title $f.Title --body "Sprint 4 frontend: $($f.Id). Tests pass locally. Please review, then squash and merge."
  } else {
    Write-Host "Open the PR here: $repoUrl/compare/main...$($f.Branch)?expand=1"
  }
  Write-Host ""
  Write-Host "$($f.Id) is pushed. Ask Shawon to review and squash-merge it, then run this script again."
  G checkout main
  exit 0
}

# All three merged: docs update
$docs = @("$HOME\Downloads\sprint4\finish_sprint4_docs.py", "$HOME\Downloads\files2\finish_sprint4_docs.py") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $docs) { throw "finish_sprint4_docs.py not found in Downloads\sprint4 or Downloads\files2." }
$docsBranch = "frontend/sprint4-docs"
if (& git ls-remote --heads origin $docsBranch) { Write-Host "Docs branch already pushed. Ask Shawon to merge it. Sprint 4 steps are finished."; exit 0 }
G checkout -B $docsBranch main
& $py $docs
if ($LASTEXITCODE -ne 0) { throw "The docs script stopped. Read its message above." }
G add docs/frontend/README.md docs/frontend/sprints/sprint-4.md docs/shared/decisions.md
G commit -m "docs(frontend): tick Sprint 4 features and record assumptions"
G push -u origin $docsBranch
if (Get-Command gh -ErrorAction SilentlyContinue) {
  & gh pr create --base main --head $docsBranch --title "docs(frontend): tick Sprint 4 features and record assumptions" --body "Ticks FE-017 to FE-019 and records the Sprint 4 assumptions."
} else { Write-Host "Open the PR here: $repoUrl/compare/main...$docsBranch?expand=1" }
G checkout main
Write-Host "All Sprint 4 frontend steps are done. Waiting only for review and merge of the docs PR."

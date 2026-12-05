# Para o Paperclip dentro do WSL.
$repo = if ($env:AVS_WSL_REPO) { $env:AVS_WSL_REPO } else { '~/avs' }
wsl -e bash -lc "cd $repo && bash scripts/stop.sh"

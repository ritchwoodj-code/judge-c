# Judge-C video, scene 10 row 2: the README build commands from a clone, typed and never run.
# Record from the repo root: vhs video/tapes/build.tape
# The hidden prelude shadows cd and uv with no-op shell functions, so each Enter only draws a new
# prompt: the directory never changes, no environment syncs and no test runs.
Output video/tapes/build.mp4

Set Shell "bash"
Set FontFamily "JetBrains Mono"
Set FontSize 30
Set Width 1344
Set Height 756
Set Padding 48
Set BorderRadius 8
Set TypingSpeed 55ms
Set CursorBlink false
Set Theme { "name": "judge-c", "background": "#fdf8ee", "foreground": "#1a1a1a", "cursor": "#D4900A", "selection": "#f1e2bf", "black": "#1a1a1a", "red": "#a63d2a", "green": "#4f6b2e", "yellow": "#D4900A", "blue": "#2f5d7c", "magenta": "#7a4a6b", "cyan": "#2f6f6a", "white": "#f4ecdb", "brightBlack": "#5a5248", "brightRed": "#c0533c", "brightGreen": "#647f3f", "brightYellow": "#e0a52c", "brightBlue": "#3e7397", "brightMagenta": "#93617f", "brightCyan": "#3d8781", "brightWhite": "#fdf8ee" }

Hide
Type "cd() { :; }; uv() { :; }; export PS1='$ '; clear"
Enter
Sleep 500ms
Show

Sleep 600ms
Type "cd environments/judge_c_construction"
Sleep 700ms
Enter
Sleep 500ms
Type "uv sync"
Sleep 700ms
Enter
Sleep 500ms
Type "uv run pytest tests"
Sleep 3s

# Judge-C video, scene 10 row 1: the Hub install command, typed and never run.
# Record from the repo root: vhs video/tapes/install.tape
# The hidden prelude shadows prime with a no-op shell function, and the tape never presses Enter
# on the visible line, so nothing installs during the take.
Output video/tapes/install.mp4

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
Type "prime() { :; }; export PS1='$ '; clear"
Enter
Sleep 500ms
Show

Sleep 600ms
Type "prime env install judge-c/judge-c-construction"
Sleep 3s

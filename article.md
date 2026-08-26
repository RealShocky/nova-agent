# 🤖 Introducing Grunty: Your AI-Powered Computer Assistant

Hey everyone! 👋 Super excited to share **Grunty** - an open-source desktop app that lets AI control your computer using Claude's new computer use capability! 

## ✨ What Makes Grunty Special?

- 🎮 **Full Computer Control**: Ask AI to do ANYTHING on your computer - browse the web, write code, edit files, you name it!
- 🗣️ **Voice Control**: Built-in voice commands for a hands-free experience
- 🔄 **Multi-Provider Support**: Works with different AI providers (currently supports Claude)
- 🎨 **Modern UI**: Clean PyQt interface with dark mode support
- ⚡ **Productivity Shortcuts**: Quick keybindings for common actions
- 🔒 **Security-First**: Environment variables for API keys, no hardcoded secrets

## 🛠️ Key Features

1. **Natural Language Control**
   - Control your computer just by describing what you want
   - No need to learn complex commands or syntax

2. **Smart Actions**
   - Mouse movements and clicks
   - Keyboard input and shortcuts
   - Screenshot analysis for context
   - Web browsing and interaction

3. **Developer Tools**
   - Code editing and file management
   - Terminal command execution
   - Git integration
   - Multi-provider flexibility

4. **Productivity Boosters**
   - System tray integration
   - Keyboard shortcuts
   - Voice commands
   - Customizable system prompts

## ⚡ Quick Start

1. Get an Anthropic API key from their [dashboard](https://console.anthropic.com/dashboard)
2. Clone and setup:
```bash
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
```
3. Add your API key:
```bash
echo "ANTHROPIC_API_KEY=your-key-here" > .env
```
4. Run:
```bash
python run.py
```

## 🎯 Pro Tips

- 🦊 Works best with Firefox for UI detection
- 🗣️ Try voice commands for hands-free control
- ⌨️ Essential shortcuts:
  - `Ctrl + Enter`: Execute instruction
  - `Ctrl + C`: Stop current action
  - `Ctrl + W`: Minimize to tray
  - `Ctrl + Q`: Quit app

## ⚠️ Important Notes

- This is experimental software - use with caution
- The AI can control your mouse and keyboard
- Screenshots are sent to Anthropic during actions
- Hide sensitive information when using

## 🤝 Contributing

We welcome contributions! Whether it's:
- 🐛 Bug fixes
- ✨ New features
- 📚 Documentation
- 🎨 UI improvements

## 🔮 Future Plans

1. More AI providers
2. Enhanced voice control
3. Custom action plugins
4. Performance optimizations
5. Advanced UI detection

## 🔗 Links

- [GitHub Repo](https://github.com/suitedaces/computer-agent)
- [Issue Tracker](https://github.com/suitedaces/computer-agent/issues)
- [Claude Computer Use Docs](https://www.anthropic.com/news/3-5-models-and-computer-use)

Let us know what you think! We're excited to see what amazing things you'll build with Grunty! 🚀

#ai #automation #opensource #python #claude

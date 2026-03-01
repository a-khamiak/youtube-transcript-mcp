# YouTube Transcript MCP Server

Gives Claude the ability to read YouTube video transcripts automatically. Whenever you paste a YouTube link, Claude fetches the transcript and can discuss, summarize, or analyze the video content — no manual steps needed.

## How It Works

- Uses `youtube-transcript-api` to pull captions directly from YouTube (no third-party sites)
- Supports any YouTube URL format (watch, short, embed, bare ID)
- Falls back to auto-generated captions if manual captions unavailable
- Multi-language support with priority ordering
- Returns timestamped or plain text

## Setup

### 1. Install dependencies

```bash
cd youtube-transcript-mcp
pip install mcp[cli] youtube-transcript-api pydantic
```

Or with uv (recommended):
```bash
uv pip install mcp[cli] youtube-transcript-api pydantic
```

### 2. Test it works

```bash
python server.py --help
```

### 3. Connect to Claude

#### Option A: Claude Desktop

Add to your Claude Desktop config file:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "youtube_mcp": {
      "command": "python",
      "args": ["/FULL/PATH/TO/youtube-transcript-mcp/server.py"]
    }
  }
}
```

If using uv, replace with:
```json
{
  "mcpServers": {
    "youtube_mcp": {
      "command": "uv",
      "args": ["run", "--directory", "/FULL/PATH/TO/youtube-transcript-mcp", "python", "server.py"]
    }
  }
}
```

Then restart Claude Desktop. You should see a hammer icon (🔨) indicating tools are available.

#### Option B: Claude Code

```bash
claude mcp add youtube_mcp -- python /FULL/PATH/TO/youtube-transcript-mcp/server.py
```

## Making Claude Use It Automatically

The tool description includes explicit instructions for Claude to use it whenever a YouTube URL appears. In practice:

- **Claude Desktop**: Claude will see the tool and auto-invoke it when you paste a YT link. If it doesn't on the first try, just say: *"Use the youtube transcript tool whenever I share a YouTube link"* — Claude will remember for that conversation.
- **Claude Code**: Same behavior. Claude Code is generally more aggressive about auto-using available tools.

For **Claude.ai Projects** (like this conversation), MCP servers aren't directly connectable yet — you'd need Claude Desktop or Claude Code.

## Tool Reference

### `youtube_get_transcript`

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `url` | string | required | YouTube URL or 11-char video ID |
| `languages` | list[str] | `["en"]` | Preferred language codes in priority order |
| `include_timestamps` | bool | `true` | Prepend `[MM:SS]` timestamps |

### Example responses

**With timestamps:**
```
[0:00] Hey everyone, welcome back to the channel
[0:03] Today we're going to talk about context engineering
[0:07] which is something I've been thinking about a lot lately
```

**Without timestamps:**
```
Hey everyone, welcome back to the channel Today we're going to talk about context engineering which is something I've been thinking about a lot lately
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| "Transcripts disabled" | Video owner turned off captions — nothing you can do |
| "Video unavailable" | Private, deleted, or region-restricted video |
| Wrong language | Pass `languages: ["ru", "en"]` to prefer Russian, fallback English |
| No transcript at all | Some videos genuinely have no captions (live streams, very new uploads) |

# Building Your Own Ollama-Like Tool

## What Ollama Actually Does

```
┌─────────────────────────────────────────────────────────────┐
│                         User Interface                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │   CLI    │  │   API    │  │  Desktop │  │   Web    │   │
│  │ Commands │  │ Endpoints│  │   App    │  │   UI     │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Server (Go/Rust)                       │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  /api/generate   - Text generation                    │  │
│  │  /api/chat       - Chat completions                   │  │
│  │  /api/embeddings - Get embeddings                     │  │
│  │  /api/pull       - Download models                    │  │
│  │  /api/push       - Upload models                      │  │
│  │  /api/list       - List local models                  │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Model Manager                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  - Download models from registry                      │  │
│  │  - Store models in ~/.your-tool/models/               │  │
│  │  - Convert between formats (HF → GGUF)               │  │
│  │  - Manage model versions                              │  │
│  │  - Handle quantization (Q4, Q5, Q8, etc.)            │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│               Inference Engine (llama.cpp)                    │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  - Load GGUF model files                             │  │
│  │  - Run inference on CPU/GPU                           │  │
│  │  - Handle tokenization                                │  │
│  │  - Stream responses                                   │  │
│  │  - Memory management                                  │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Hardware Layer                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │   CPU    │  │ NVIDIA   │  │   AMD    │  │  Apple   │   │
│  │  (AVX2)  │  │  (CUDA)  │  │  (ROCm)  │  │ (Metal)  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Architecture Options

### Option 1: Wrapper Around llama.cpp (Recommended)

**Pros**: Fastest path, battle-tested inference
**Cons**: Depends on external project

### Option 2: Build Inference Engine from Scratch

**Pros**: Full control, learning experience
**Cons**: Months of work, hard to optimize

### Option 3: Use Other Engines (vLLM, MLX, etc.)

**Pros**: Different optimizations
**Cons**: More complex, less mature for local use

---

## Implementation Plan

### Phase 1: Basic CLI + llama.cpp (1-2 weeks)

### Phase 2: API Server + Model Management (2-4 weeks)

### Phase 3: GPU Support + Optimization (2-4 weeks)

### Phase 4: Polish + Distribution (2-4 weeks)

---

## Step-by-Step Implementation

### Step 1: Project Structure

```
my-llm-tool/
├── cmd/
│   └── myllm/
│       └── main.go           # CLI entry point
├── internal/
│   ├── api/
│   │   ├── server.go         # HTTP API server
│   │   ├── handlers.go       # Request handlers
│   │   └── middleware.go     # Auth, logging, etc.
│   ├── engine/
│   │   ├── llama.go          # llama.cpp wrapper
│   │   ├── inference.go      # Inference logic
│   │   └── tokenizer.go      # Tokenization
│   ├── model/
│   │   ├── manager.go        # Model management
│   │   ├── downloader.go     # Download models
│   │   ├── converter.go      # Format conversion
│   │   └── registry.go       # Model registry
│   └── config/
│       └── config.go         # Configuration
├── pkg/
│   ├── client/
│   │   └── client.go         # Go client library
│   └── types/
│       └── types.go          # Shared types
├── go.mod
├── go.sum
└── README.md
```

### Step 2: llama.cpp Integration

```go
// internal/engine/llama.go
package engine

/*
#cgo CFLAGS: -I${SRCDIR}/../../llama.cpp
#cgo LDFLAGS: -L${SRCDIR}/../../llama.cpp/build -lllama -lm -lstdc++
#include "llama.h"
#include <stdlib.h>

// Helper functions for CGo
static struct llama_model* load_model(const char* path, int n_gpu_layers) {
    struct llama_model_params params = llama_model_default_params();
    params.n_gpu_layers = n_gpu_layers;
    return llama_model_load_from_file(path, params);
}

static struct llama_context* create_context(struct llama_model* model, int n_ctx) {
    struct llama_context_params params = llama_context_default_params();
    params.n_ctx = n_ctx;
    params.n_batch = 512;
    return llama_new_context_with_model(model, params);
}
*/
import "C"
import (
    "errors"
    "unsafe"
)

type Model struct {
    model   *C.struct_llama_model
    context *C.struct_llama_context
}

func LoadModel(modelPath string, nGPULayers int) (*Model, error) {
    cPath := C.CString(modelPath)
    defer C.free(unsafe.Pointer(cPath))
    
    model := C.load_model(cPath, C.int(nGPULayers))
    if model == nil {
        return nil, errors.New("failed to load model")
    }
    
    ctx := C.create_context(model, 4096)
    if ctx == nil {
        return nil, errors.New("failed to create context")
    }
    
    return &Model{
        model:   model,
        context: ctx,
    }, nil
}

func (m *Model) Generate(prompt string, maxTokens int) (string, error) {
    // Tokenize input
    // Run inference
    // Detokenize output
    // Return generated text
}

func (m *Model) Close() {
    C.llama_free(m.context)
    C.llama_model_free(m.model)
}
```

### Step 3: Model Manager

```go
// internal/model/manager.go
package model

import (
    "encoding/json"
    "fmt"
    "io"
    "net/http"
    "os"
    "path/filepath"
)

type ModelManager struct {
    modelsDir string
    registry  string
}

type ModelInfo struct {
    Name        string `json:"name"`
    Description string `json:"description"`
    Size        int64  `json:"size"`
    URL         string `json:"url"`
    SHA256      string `json:"sha256"`
    Parameters  string `json:"parameters"`
    Quantization string `json:"quantization"`
}

func NewModelManager() *ModelManager {
    homeDir, _ := os.UserHomeDir()
    modelsDir := filepath.Join(homeDir, ".myllm", "models")
    os.MkdirAll(modelsDir, 0755)
    
    return &ModelManager{
        modelsDir: modelsDir,
        registry:  "https://registry.myllm.com",
    }
}

func (mm *ModelManager) Pull(modelName string) error {
    // Get model info from registry
    info, err := mm.getRegistryInfo(modelName)
    if err != nil {
        return err
    }
    
    // Check if already downloaded
    if mm.isDownloaded(modelName) {
        fmt.Printf("Model %s already downloaded\n", modelName)
        return nil
    }
    
    // Download model
    return mm.downloadModel(info)
}

func (mm *ModelManager) getRegistryInfo(modelName string) (*ModelInfo, error) {
    resp, err := http.Get(fmt.Sprintf("%s/v2/library/%s/latest", mm.registry, modelName))
    if err != nil {
        return nil, err
    }
    defer resp.Body.Close()
    
    var info ModelInfo
    json.NewDecoder(resp.Body).Decode(&info)
    return &info, nil
}

func (mm *ModelManager) downloadModel(info *ModelInfo) error {
    fmt.Printf("Downloading %s (%s)...\n", info.Name, formatSize(info.Size))
    
    modelPath := filepath.Join(mm.modelsDir, info.Name+".gguf")
    
    resp, err := http.Get(info.URL)
    if err != nil {
        return err
    }
    defer resp.Body.Close()
    
    file, err := os.Create(modelPath)
    if err != nil {
        return err
    }
    defer file.Close()
    
    // Download with progress bar
    _, err = io.Copy(file, &progressReader{
        reader: resp.Body,
        total:  info.Size,
    })
    
    return err
}

func (mm *ModelManager) List() []string {
    entries, _ := os.ReadDir(mm.modelsDir)
    var models []string
    for _, entry := range entries {
        if filepath.Ext(entry.Name()) == ".gguf" {
            models = append(models, entry.Name())
        }
    }
    return models
}

func (mm *ModelManager) GetModelPath(modelName string) string {
    return filepath.Join(mm.modelsDir, modelName+".gguf")
}
```

### Step 4: API Server

```go
// internal/api/server.go
package api

import (
    "encoding/json"
    "net/http"
    "github.com/gorilla/mux"
)

type Server struct {
    router  *mux.Router
    engine  *engine.ModelManager
}

func NewServer() *Server {
    s := &Server{
        router: mux.NewRouter(),
        engine: engine.NewModelManager(),
    }
    s.setupRoutes()
    return s
}

func (s *Server) setupRoutes() {
    // OpenAI-compatible API
    s.router.HandleFunc("/v1/chat/completions", s.handleChatCompletion).Methods("POST")
    s.router.HandleFunc("/v1/completions", s.handleCompletion).Methods("POST")
    s.router.HandleFunc("/v1/embeddings", s.handleEmbeddings).Methods("POST")
    
    // Ollama-compatible API
    s.router.HandleFunc("/api/generate", s.handleGenerate).Methods("POST")
    s.router.HandleFunc("/api/chat", s.handleChat).Methods("POST")
    s.router.HandleFunc("/api/pull", s.handlePull).Methods("POST")
    s.router.HandleFunc("/api/push", s.handlePush).Methods("POST")
    s.router.HandleFunc("/api/list", s.handleList).Methods("GET")
    s.router.HandleFunc("/api/show", s.handleShow).Methods("POST")
    s.router.HandleFunc("/api/tags", s.handleTags).Methods("GET")
}

type ChatRequest struct {
    Model    string    `json:"model"`
    Messages []Message `json:"messages"`
    Stream   bool      `json:"stream"`
}

type Message struct {
    Role    string `json:"role"`
    Content string `json:"content"`
}

type ChatResponse struct {
    Model   string  `json:"model"`
    Message Message `json:"message"`
    Done    bool    `json:"done"`
}

func (s *Server) handleChat(w http.ResponseWriter, r *http.Request) {
    var req ChatRequest
    json.NewDecoder(r.Body).Decode(&req)
    
    // Load model
    model, err := s.engine.LoadModel(req.Model)
    if err != nil {
        http.Error(w, err.Error(), http.StatusInternalServerError)
        return
    }
    defer model.Close()
    
    // Build prompt from messages
    prompt := buildPrompt(req.Messages)
    
    if req.Stream {
        // Streaming response
        s.handleStream(w, model, prompt)
    } else {
        // Non-streaming response
        response, err := model.Generate(prompt, 2048)
        if err != nil {
            http.Error(w, err.Error(), http.StatusInternalServerError)
            return
        }
        
        json.NewEncoder(w).Encode(ChatResponse{
            Model: req.Model,
            Message: Message{
                Role:    "assistant",
                Content: response,
            },
            Done: true,
        })
    }
}

func (s *Server) handleStream(w http.ResponseWriter, model *engine.Model, prompt string) {
    w.Header().Set("Content-Type", "text/event-stream")
    w.Header().Set("Cache-Control", "no-cache")
    w.Header().Set("Connection", "keep-alive")
    
    flusher, ok := w.(http.Flusher)
    if !ok {
        http.Error(w, "Streaming not supported", http.StatusInternalServerError)
        return
    }
    
    // Stream tokens
    for token := range model.GenerateStream(prompt) {
        data, _ := json.Marshal(map[string]interface{}{
            "model": model.Name,
            "message": map[string]string{
                "role":    "assistant",
                "content": token,
            },
            "done": false,
        })
        
        fmt.Fprintf(w, "data: %s\n\n", data)
        flusher.Flush()
    }
    
    // Send final message
    data, _ := json.Marshal(map[string]interface{}{
        "done": true,
    })
    fmt.Fprintf(w, "data: %s\n\n", data)
    flusher.Flush()
}

func (s *Server) handlePull(w http.ResponseWriter, r *http.Request) {
    var req struct {
        Name string `json:"name"`
    }
    json.NewDecoder(r.Body).Decode(&req)
    
    // Stream download progress
    w.Header().Set("Content-Type", "text/event-stream")
    
    for progress := range s.engine.PullModel(req.Name) {
        data, _ := json.Marshal(progress)
        fmt.Fprintf(w, "data: %s\n\n", data)
        w.(http.Flusher).Flush()
    }
}

func (s *Server) Start(addr string) error {
    return http.ListenAndServe(addr, s.router)
}
```

### Step 5: CLI Interface

```go
// cmd/myllm/main.go
package main

import (
    "bufio"
    "fmt"
    "os"
    "strings"
    
    "github.com/spf13/cobra"
    "myllm/internal/client"
)

var rootCmd = &cobra.Command{
    Use:   "myllm",
    Short: "Your personal LLM tool",
}

var runCmd = &cobra.Command{
    Use:   "run [model]",
    Short: "Run a model",
    Args:  cobra.ExactArgs(1),
    Run: func(cmd *cobra.Command, args []string) {
        modelName := args[0]
        c := client.New("http://localhost:11434")
        
        fmt.Printf(">>> Running %s (Type 'exit' to quit)\n\n", modelName)
        
        scanner := bufio.NewScanner(os.Stdin)
        messages := []client.Message{}
        
        for {
            fmt.Print(">>> ")
            if !scanner.Scan() {
                break
            }
            
            input := strings.TrimSpace(scanner.Text())
            if input == "exit" {
                break
            }
            
            messages = append(messages, client.Message{
                Role:    "user",
                Content: input,
            })
            
            // Stream response
            stream, err := c.ChatStream(modelName, messages)
            if err != nil {
                fmt.Printf("Error: %v\n", err)
                continue
            }
            
            var fullResponse string
            for chunk := range stream {
                fmt.Print(chunk)
                fullResponse += chunk
            }
            fmt.Println()
            
            messages = append(messages, client.Message{
                Role:    "assistant",
                Content: fullResponse,
            })
        }
    },
}

var pullCmd = &cobra.Command{
    Use:   "pull [model]",
    Short: "Download a model",
    Args:  cobra.ExactArgs(1),
    Run: func(cmd *cobra.Command, args []string) {
        c := client.New("http://localhost:11434")
        
        fmt.Printf("Pulling %s...\n", args[0])
        
        for progress := range c.Pull(args[0]) {
            fmt.Printf("\r%s %d%%", progress.Status, progress.Percent)
        }
        fmt.Println("\nDone!")
    },
}

var listCmd = &cobra.Command{
    Use:   "list",
    Short: "List local models",
    Run: func(cmd *cobra.Command, args []string) {
        c := client.New("http://localhost:11434")
        
        models, err := c.List()
        if err != nil {
            fmt.Printf("Error: %v\n", err)
            return
        }
        
        fmt.Println("Local models:")
        for _, m := range models {
            fmt.Printf("  - %s (%s)\n", m.Name, m.Size)
        }
    },
}

var serveCmd = &cobra.Command{
    Use:   "serve",
    Short: "Start the API server",
    Run: func(cmd *cobra.Command, args []string) {
        server := api.NewServer()
        fmt.Println("Server starting on :11434...")
        server.Start(":11434")
    },
}

func init() {
    rootCmd.AddCommand(runCmd)
    rootCmd.AddCommand(pullCmd)
    rootCmd.AddCommand(listCmd)
    rootCmd.AddCommand(serveCmd)
}

func main() {
    rootCmd.Execute()
}
```

### Step 6: Go Client Library

```go
// pkg/client/client.go
package client

import (
    "bufio"
    "bytes"
    "encoding/json"
    "fmt"
    "net/http"
)

type Client struct {
    baseURL string
}

type Message struct {
    Role    string `json:"role"`
    Content string `json:"content"`
}

type ChatRequest struct {
    Model    string    `json:"model"`
    Messages []Message `json:"messages"`
    Stream   bool      `json:"stream"`
}

func New(baseURL string) *Client {
    return &Client{baseURL: baseURL}
}

func (c *Client) Chat(model string, messages []Message) (string, error) {
    req := ChatRequest{
        Model:    model,
        Messages: messages,
        Stream:   false,
    }
    
    body, _ := json.Marshal(req)
    resp, err := http.Post(c.baseURL+"/api/chat", "application/json", bytes.NewReader(body))
    if err != nil {
        return "", err
    }
    defer resp.Body.Close()
    
    var result struct {
        Message Message `json:"message"`
    }
    json.NewDecoder(resp.Body).Decode(&result)
    
    return result.Message.Content, nil
}

func (c *Client) ChatStream(model string, messages []Message) (<-chan string, error) {
    req := ChatRequest{
        Model:    model,
        Messages: messages,
        Stream:   true,
    }
    
    body, _ := json.Marshal(req)
    resp, err := http.Post(c.baseURL+"/api/chat", "application/json", bytes.NewReader(body))
    if err != nil {
        return nil, err
    }
    
    ch := make(chan string)
    
    go func() {
        defer close(ch)
        defer resp.Body.Close()
        
        scanner := bufio.NewScanner(resp.Body)
        for scanner.Scan() {
            line := scanner.Text()
            if line == "" {
                continue
            }
            
            var chunk struct {
                Message struct {
                    Content string `json:"content"`
                } `json:"message"`
                Done bool `json:"done"`
            }
            
            json.Unmarshal([]byte(line), &chunk)
            if chunk.Done {
                break
            }
            
            ch <- chunk.Message.Content
        }
    }()
    
    return ch, nil
}

func (c *Client) Pull(model string) <-chan Progress {
    // Implementation for pulling models
}

func (c *Client) List() ([]Model, error) {
    // Implementation for listing models
}
```

---

## Alternative: Simpler Python Implementation

If Go is too complex, here's a simpler Python version:

```python
# myllm/server.py
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
import subprocess
import json

app = FastAPI()

class LlamaEngine:
    def __init__(self):
        self.process = None
    
    def generate(self, prompt: str, model: str = "llama3.1"):
        # Call llama.cpp directly
        result = subprocess.run(
            ["./llama-cli", "-m", f"models/{model}.gguf", "-p", prompt, "-n", "512"],
            capture_output=True,
            text=True
        )
        return result.stdout

engine = LlamaEngine()

@app.post("/api/chat")
async def chat(request: Request):
    data = await request.json()
    model = data.get("model", "llama3.1")
    messages = data.get("messages", [])
    
    # Build prompt
    prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
    
    # Generate
    response = engine.generate(prompt, model)
    
    return {
        "model": model,
        "message": {"role": "assistant", "content": response},
        "done": True
    }

@app.post("/api/generate")
async def generate(request: Request):
    data = await request.json()
    prompt = data.get("prompt", "")
    model = data.get("model", "llama3.1")
    
    # Stream response
    def stream():
        for token in engine.generate_stream(prompt, model):
            yield json.dumps({"response": token}) + "\n"
    
    return StreamingResponse(stream(), media_type="text/plain")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=11434)
```

---

## Key Features to Implement

### Must-Have (MVP):
- [ ] Load GGUF models
- [ ] Chat API endpoint
- [ ] Streaming responses
- [ ] CLI interface
- [ ] Basic model management

### Should-Have:
- [ ] OpenAI-compatible API
- [ ] Model downloading
- [ ] GPU acceleration
- [ ] Multiple concurrent requests

### Nice-to-Have:
- [ ] Model quantization
- [ ] Web UI
- [ ] Model registry
- [ ] Fine-tuning support

---

## Tech Stack Recommendation

| Component | Technology |
|-----------|-----------|
| **Language** | Go (fast, good CGo support) or Rust |
| **Inference** | llama.cpp |
| **API** | net/http or gorilla/mux |
| **CLI** | cobra |
| **Alternative** | Python + FastAPI (simpler) |

---

## Resources

- [llama.cpp](https://github.com/ggerganov/llama.cpp) - Core inference engine
- [Ollama Source](https://github.com/ollama/ollama) - Reference implementation
- [GGUF Format](https://github.com/ggerganov/llama.cpp/blob/master/gguf.md) - Model format spec
- [OpenAI API Spec](https://platform.openai.com/docs/api-reference) - API compatibility

---

## Estimated Timeline

| Phase | Duration | Difficulty |
|-------|----------|-----------|
| Basic CLI + llama.cpp | 1-2 weeks | Medium |
| API Server | 2-3 weeks | Medium |
| Model Management | 2-3 weeks | Medium |
| GPU Support | 1-2 weeks | Hard |
| Polish + Testing | 2-3 weeks | Easy |
| **Total** | **2-3 months** | **Medium-Hard** |

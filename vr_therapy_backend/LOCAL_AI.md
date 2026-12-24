# AI that runs on this computer

With these files in place a session needs no paid API key. Each part is used on
its own when its files exist, so a missing one never stops the server.

| Part | What it does | Files, inside `LOCAL_MODELS_DIR` |
|---|---|---|
| Chat | Your fine-tuned Mistral, through llama.cpp | `llama/llama-server.exe`, `mistral/mistral-7b-instruct-v0.2.Q4_K_M.gguf`, `mistral/therapy-lora.gguf` |
| Speech recognition | Turns what people say into text | `whisper-small.en/` (`model.bin`, `config.json`, `tokenizer.json`, `vocabulary.txt`) |
| Voice | Speaks the replies | `kokoro/kokoro-v1.0.onnx`, `kokoro/voices-v1.0.bin` |

Set the folder in `.env`, for example `LOCAL_MODELS_DIR=D:/TherapyModels`. It defaults
to `local_models` in the project folder. Then run `pip install -r requirements.txt`.

An API key takes priority over the local part: `OPENAI_API_KEY` for speech
recognition, `ELEVENLABS_API_KEY` for the voice. `DEEPSEEK_API_KEY` refines the
replies and chooses the place.

## Where the files come from

- llama.cpp, the Windows Vulkan build: https://github.com/ggml-org/llama.cpp/releases
- Mistral base: https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF
- Speech recognition: https://huggingface.co/Systran/faster-whisper-small.en
- Voice: https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0
- `therapy-lora.gguf` is made from `Chat_bot (Mistralai)/chat_model` with llama.cpp's
  `convert_lora_to_gguf.py --base <folder with Mistral's config.json> --outtype f16`.
  Make it again after retraining.

## Settings

`LLAMA_GPU_LAYERS` sets how many layers of the chat model go on the graphics card.
Leave it out to let llama.cpp decide. `LOCAL_VOICE` and `LOCAL_VOICE_SPEED` change the voice.

## Compact analyzer (T5)

On a graphics card under 10 GB, Mistral needs the whole card, so the emotion reader and T5 run
on the processor. T5 then uses an 8-bit copy (0.7 GB) if `LOCAL_MODELS_DIR/t5-analyzer`
exists. Make it once from the trained model, in the project folder:

```powershell
$env:USE_TF = "0"
ct2-transformers-converter --model "AI Analyzer (T5)/model/ai_analyzer_model" --output_dir D:/TherapyModels/t5-analyzer --quantization int8 --low_cpu_mem_usage
```

It found the same underlying cause as the original in six test conversations, with
small differences in the wording of the summary.

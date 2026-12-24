# 工作流定义：wf_tiled_lora_api

```json
{
  "1": {
    "class_type": "UNETLoader",
    "inputs": {
      "unet_name": "minimax_h3_fl2va_pruned_w6a8.safetensors",
      "weight_dtype": "default"
    },
    "_meta": {
      "title": "H3 UNET Loader (Tiled)"
    }
  },
  "2": {
    "class_type": "CLIPLoader",
    "inputs": {
      "clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
      "type": "minimax",
      "device": "default"
    },
    "_meta": {
      "title": "H3 CLIP Loader"
    }
  },
  "3": {
    "class_type": "VAELoader",
    "inputs": {
      "vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"
    },
    "_meta": {
      "title": "H3 Video VAE"
    }
  },
  "4": {
    "class_type": "VAELoader",
    "inputs": {
      "vae_name": "minimax_h3_audio_vae_fp32.safetensors"
    },
    "_meta": {
      "title": "H3 Audio VAE"
    }
  },
  "91": {
    "class_type": "ComfySwitchNode",
    "inputs": {
      "switch": true,
      "on_true": 768,
      "on_false": 1344
    },
    "_meta": {
      "title": "H3 Aspect Width"
    }
  },
  "92": {
    "class_type": "ComfySwitchNode",
    "inputs": {
      "switch": true,
      "on_true": 1344,
      "on_false": 768
    },
    "_meta": {
      "title": "H3 Aspect Height"
    }
  },
  "6": {
    "class_type": "MiniMaxH3ImageToVideo",
    "inputs": {
      "clip": [
        "2",
        0
      ],
      "vae": [
        "3",
        0
      ],
      "prompt": "cinematic shot, volumetric light, film grain",
      "width": [
        "91",
        0
      ],
      "height": [
        "92",
        0
      ],
      "length": 124
    },
    "_meta": {
      "title": "H3mise Prompt"
    }
  },
  "40": {
    "class_type": "LoraLoaderModelOnly",
    "inputs": {
      "model": [
        "1",
        0
      ],
      "lora_name": "h3_creature_lora-000001.safetensors",
      "strength_model": 0.85
    },
    "_meta": {
      "title": "H3 Character LoRA"
    }
  },
  "41": {
    "class_type": "MiniMaxH3Cache",
    "inputs": {
      "model": [
        "40",
        0
      ],
      "reuse_threshold": 0.3,
      "start_percent": 0.15,
      "end_percent": 0.9,
      "max_steps": 6,
      "device": "cuda",
      "verbose": false
    },
    "_meta": {
      "title": "H3 TeaCache"
    }
  },
  "42": {
    "class_type": "MiniMaxH3MemoryEfficientSageAttentionPatch",
    "inputs": {
      "model": [
        "41",
        0
      ]
    },
    "_meta": {
      "title": "H3 SageAttention"
    }
  },
  "70": {
    "class_type": "MiniMaxH3TiledSampler",
    "inputs": {
      "model": [
        "42",
        0
      ],
      "positive": [
        "6",
        0
      ],
      "negative": [
        "6",
        0
      ],
      "latent": [
        "6",
        1
      ],
      "seed": 20261009,
      "steps": 20,
      "cfg": 8.0,
      "sampler_name": "euler",
      "scheduler": "simple",
      "denoise": 1.0,
      "tile_width": 1344,
      "tile_height": 768,
      "tile_overlap": 192
    },
    "_meta": {
      "title": "H3 Tiled Sampler"
    }
  },
  "60": {
    "class_type": "VAEDecode",
    "inputs": {
      "samples": [
        "70",
        0
      ],
      "vae": [
        "3",
        0
      ]
    },
    "_meta": {
      "title": "H3 Tiled Video Decode"
    }
  },
  "61": {
    "class_type": "VAEDecodeAudio",
    "inputs": {
      "samples": [
        "70",
        0
      ],
      "vae": [
        "4",
        0
      ]
    },
    "_meta": {
      "title": "H3 Tiled Audio Decode"
    }
  },
  "62": {
    "class_type": "CreateVideo",
    "inputs": {
      "images": [
        "60",
        0
      ],
      "audio": [
        "61",
        0
      ],
      "fps": 24,
      "bit_depth": "auto"
    },
    "_meta": {
      "title": "H3 Tiled Create Video"
    }
  },
  "63": {
    "class_type": "SaveVideo",
    "inputs": {
      "video": [
        "62",
        0
      ],
      "filename_prefix": "h3mise/timeline",
      "format": "auto",
      "codec": "auto"
    },
    "_meta": {
      "title": "H3 Tiled Video Output"
    }
  }
}
```

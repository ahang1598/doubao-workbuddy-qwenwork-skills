# 工作流定义：wf_timeline_api

```json
{
  "1": {
    "class_type": "UNETLoader",
    "inputs": {
      "unet_name": "minimax_h3_fl2va_pruned_w6a8.safetensors",
      "weight_dtype": "default"
    },
    "_meta": {
      "title": "H3 UNET Loader (T2VA)"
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
  "50": {
    "class_type": "MiniMaxH3TimelinePlanner",
    "inputs": {
      "width": [
        "91",
        0
      ],
      "height": [
        "92",
        0
      ],
      "generation_seconds": 5.0,
      "timeline_data": "{\"selection\": {\"start\": 0.0, \"duration\": 5.0}, \"videoAudioEnabled\": true, \"images\": [], \"audios\": [], \"videoClips\": [], \"segmentConfig\": {\"count\": 1, \"activeIndex\": 0, \"mode\": \"timeline\", \"segments\": [{\"startFrame\": 0, \"endFrame\": 124, \"prompt\": \"空镜缓推起幅，主体入画后动作连贯，镜头稳定无突变\"}]}}"
    },
    "_meta": {
      "title": "H3 Timeline Planner"
    }
  },
  "51": {
    "class_type": "MiniMaxH3TimelineEncoder",
    "inputs": {
      "clip": [
        "2",
        0
      ],
      "vae": [
        "3",
        0
      ],
      "audio_vae": [
        "4",
        0
      ],
      "plan": [
        "50",
        0
      ],
      "prompt": "cinematic shot, volumetric light, film grain",
      "ref_image_size": "match"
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
      "lora_name": "h3_anime_lora-000001.safetensors",
      "strength_model": 0.8
    },
    "_meta": {
      "title": "H3 Topic LoRA"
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
  "10": {
    "class_type": "RandomNoise",
    "inputs": {
      "noise_seed": 20261009
    },
    "_meta": {
      "title": "H3 Noise"
    }
  },
  "11": {
    "class_type": "BasicGuider",
    "inputs": {
      "model": [
        "42",
        0
      ],
      "conditioning": [
        "51",
        0
      ]
    },
    "_meta": {
      "title": "H3 Guider"
    }
  },
  "12": {
    "class_type": "KSamplerSelect",
    "inputs": {
      "sampler_name": "euler"
    },
    "_meta": {
      "title": "H3 Sampler Select"
    }
  },
  "13": {
    "class_type": "BasicScheduler",
    "inputs": {
      "model": [
        "42",
        0
      ],
      "scheduler": "simple",
      "steps": 20,
      "denoise": 1
    },
    "_meta": {
      "title": "H3mise Steps"
    }
  },
  "14": {
    "class_type": "SamplerCustomAdvanced",
    "inputs": {
      "noise": [
        "10",
        0
      ],
      "guider": [
        "11",
        0
      ],
      "sampler": [
        "12",
        0
      ],
      "sigmas": [
        "13",
        0
      ],
      "latent_image": [
        "51",
        1
      ]
    },
    "_meta": {
      "title": "H3 Sampler"
    }
  },
  "60": {
    "class_type": "VAEDecode",
    "inputs": {
      "samples": [
        "14",
        0
      ],
      "vae": [
        "3",
        0
      ]
    },
    "_meta": {
      "title": "H3 Timeline Video Decode"
    }
  },
  "61": {
    "class_type": "VAEDecodeAudio",
    "inputs": {
      "samples": [
        "14",
        0
      ],
      "vae": [
        "4",
        0
      ]
    },
    "_meta": {
      "title": "H3 Timeline Audio Decode"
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
      "title": "H3 Timeline Create Video"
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
      "title": "H3 Timeline Video Output"
    }
  }
}
```

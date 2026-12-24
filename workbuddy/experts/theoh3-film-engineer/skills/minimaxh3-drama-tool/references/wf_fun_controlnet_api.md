# 工作流定义：wf_fun_controlnet_api

```json
{
  "1": {
    "class_type": "UNETLoader",
    "inputs": {
      "unet_name": "minimax_h3_ref2va_pruned_w6a8.safetensors",
      "weight_dtype": "default"
    },
    "_meta": {
      "title": "H3 UNET Loader (FunControlNet)"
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
    "class_type": "ModelPatchLoader",
    "inputs": {
      "name": "minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors"
    },
    "_meta": {
      "title": "H3 Fun ControlNet Patch"
    }
  },
  "51": {
    "class_type": "MiniMaxH3FunControlNetApply",
    "inputs": {
      "model": [
        "1",
        0
      ],
      "model_patch": [
        "50",
        0
      ],
      "vae": [
        "3",
        0
      ],
      "control_video": [
        "53",
        0
      ],
      "strength": 1.0,
      "start_percent": 0.0,
      "end_percent": 1.0
    },
    "_meta": {
      "title": "H3 Fun ControlNet Apply"
    }
  },
  "52": {
    "class_type": "LoadVideo",
    "inputs": {
      "file": "M1_开场_00005_.mp4"
    },
    "_meta": {
      "title": "H3mise Control Video"
    }
  },
  "53": {
    "class_type": "GetVideoComponents",
    "inputs": {
      "video": [
        "52",
        0
      ]
    },
    "_meta": {
      "title": "H3 Control Video Frames"
    }
  },
  "54": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Identity Ref"
    }
  },
  "6": {
    "class_type": "MiniMaxH3ReferenceToVideo",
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
      "prompt": "cinematic shot, film grain, follow the motion of the reference video",
      "width": [
        "91",
        0
      ],
      "height": [
        "92",
        0
      ],
      "length": 124,
      "ref_image_size": "match",
      "ref_images.ref_image_0": [
        "54",
        0
      ]
    },
    "_meta": {
      "title": "H3mise Prompt"
    }
  },
  "40": {
    "class_type": "LoraLoaderModelOnly",
    "inputs": {
      "model": [
        "51",
        0
      ],
      "lora_name": "h3_anime_lora-000001.safetensors",
      "strength_model": 0.8
    },
    "_meta": {
      "title": "H3 Topic LoRA"
    }
  },
  "42": {
    "class_type": "MiniMaxH3MemoryEfficientSageAttentionPatch",
    "inputs": {
      "model": [
        "40",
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
        "6",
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
      "sampler_name": "res_multistep"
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
      "scheduler": "beta",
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
        "6",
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
      "title": "H3 FunControlNet Video Decode"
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
      "title": "H3 FunControlNet Audio Decode"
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
      "title": "H3 FunControlNet Create Video"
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
      "title": "H3 FunControlNet Video Output"
    }
  }
}
```

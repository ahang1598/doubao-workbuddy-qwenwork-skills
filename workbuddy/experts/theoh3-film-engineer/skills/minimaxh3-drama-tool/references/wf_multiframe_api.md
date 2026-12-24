# 工作流定义：wf_multiframe_api

```json
{
  "1": {
    "class_type": "UNETLoader",
    "inputs": {
      "unet_name": "minimax_h3_ref2va_pruned_w6a8.safetensors",
      "weight_dtype": "default"
    },
    "_meta": {
      "title": "H3 UNET Loader (Multiframe)"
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
  "22": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Ref Image 1"
    }
  },
  "23": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Ref Image 2"
    }
  },
  "24": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Ref Image 3"
    }
  },
  "25": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Ref Image 4"
    }
  },
  "26": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Keyframe A"
    }
  },
  "29": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Keyframe B"
    }
  },
  "30": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "placeholder.png"
    },
    "_meta": {
      "title": "H3mise Keyframe C"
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
      "prompt": "<image_1> controls identity, <image_2> controls style. cinematic shot, film grain",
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
        "22",
        0
      ],
      "ref_images.ref_image_1": [
        "23",
        0
      ],
      "ref_images.ref_image_2": [
        "24",
        0
      ],
      "ref_images.ref_image_3": [
        "25",
        0
      ]
    },
    "_meta": {
      "title": "H3mise Prompt"
    }
  },
  "31": {
    "class_type": "ComfyMathExpression",
    "inputs": {
      "expression": "31 / 4 * 1",
      "values.a": 1
    },
    "_meta": {
      "title": "H3 Frame Index"
    }
  },
  "32": {
    "class_type": "ComfyMathExpression",
    "inputs": {
      "expression": "124 / 2 * 1",
      "values.a": 1
    },
    "_meta": {
      "title": "H3 Frame Index"
    }
  },
  "33": {
    "class_type": "ComfyMathExpression",
    "inputs": {
      "expression": "124 / 4 * 3",
      "values.a": 1
    },
    "_meta": {
      "title": "H3 Frame Index"
    }
  },
  "43": {
    "class_type": "MiniMaxH3AddGuide",
    "inputs": {
      "positive": [
        "6",
        0
      ],
      "latent": [
        "6",
        1
      ],
      "frame_idx": [
        "31",
        1
      ],
      "vae": [
        "3",
        0
      ],
      "audio_vae": [
        "4",
        0
      ],
      "image": [
        "26",
        0
      ]
    },
    "_meta": {
      "title": "H3 Keyframe Guide 3"
    }
  },
  "44": {
    "class_type": "MiniMaxH3AddGuide",
    "inputs": {
      "positive": [
        "43",
        0
      ],
      "latent": [
        "6",
        1
      ],
      "frame_idx": [
        "32",
        1
      ],
      "vae": [
        "3",
        0
      ],
      "audio_vae": [
        "4",
        0
      ],
      "image": [
        "29",
        0
      ]
    },
    "_meta": {
      "title": "H3 Keyframe Guide 4"
    }
  },
  "45": {
    "class_type": "MiniMaxH3AddGuide",
    "inputs": {
      "positive": [
        "44",
        0
      ],
      "latent": [
        "6",
        1
      ],
      "frame_idx": [
        "33",
        1
      ],
      "vae": [
        "3",
        0
      ],
      "audio_vae": [
        "4",
        0
      ],
      "image": [
        "30",
        0
      ]
    },
    "_meta": {
      "title": "H3 Keyframe Guide 5"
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
        "45",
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
      "title": "H3 Multiframe Video Decode"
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
      "title": "H3 Multiframe Audio Decode"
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
      "title": "H3 Multiframe Create Video"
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
      "title": "H3 Multiframe Video Output"
    }
  }
}
```

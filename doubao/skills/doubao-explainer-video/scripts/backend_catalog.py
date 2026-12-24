"""Small routing metadata. Importing this module does not load any renderer."""
BACKENDS = {
    'svg-canvas': {'template': 'assets/backends/svg-canvas', 'runtime': 'assets/browser-runtime', 'label': 'SVG / Canvas', 'reference': 'references/backends/svg-canvas.md'},
    'remotion': {'template': 'assets/remotion-template', 'label': 'Remotion', 'reference': 'references/backends/remotion.md'},
    'p5': {'template': 'assets/backends/p5', 'runtime': 'assets/browser-runtime', 'label': 'p5.js / optional p5.brush', 'reference': 'references/backends/p5.md'},
    'three': {'template': 'assets/backends/three', 'runtime': 'assets/browser-runtime', 'label': 'Three.js', 'reference': 'references/backends/three.md'},
    'manim': {'template': 'assets/backends/manim', 'label': 'Manim Community Edition', 'reference': 'references/backends/manim.md'},
    'native-canvas': {'template': 'assets/backends/native-canvas', 'label': 'Native Canvas + PyAV', 'reference': 'references/backends/native-canvas.md'},
}

# Capability metadata is small; importing this catalog does not read its assets.
CAPABILITIES = {
    'flow-field-2d': {
        'backend': 'svg-canvas',
        'template': 'assets/capabilities/flow-field-2d',
        'reference': 'references/capabilities/flow-field-2d.md',
        'label': 'Frame-driven 2-D flow and ink effects',
        'configFiles': ('flow-plan.json',),
        'sourceFiles': ('src/package.json', 'src/flow-field.js', 'src/flow-stage.js',
                        'src/flow-plan.js', 'src/flow-timeline.js',
                        'src/flow-renderer.js', 'src/index.js'),
        'compositionTemplate': True,
    },
    'spatial-scene-3d': {
        'backend': 'three',
        'template': 'assets/capabilities/spatial-scene-3d',
        'reference': 'references/capabilities/spatial-scene-3d.md',
        'label': 'Frame-driven spatial scenes and camera tracks',
        'configFiles': ('spatial-plan.json',),
        'sourceFiles': ('src/package.json', 'src/video.js', 'src/camera.js', 'src/frame-driver.js',
                        'src/config.js', 'src/navigation.js', 'src/scene-spec.js', 'src/materials.js',
                        'src/index.js'),
        'compositionTemplate': True,
    },
    'three-product-motion': {
        'backend': 'three',
        'template': 'assets/capabilities/three-product-motion',
        'reference': 'references/capabilities/three-product-motion.md',
        'label': 'Three.js product motion',
        'configFiles': ('product-motion.json',),
        'sourceFiles': ('src/product-motion/assets.mjs', 'src/product-motion/motion.mjs', 'src/product-motion/effects.mjs'),
    },
}

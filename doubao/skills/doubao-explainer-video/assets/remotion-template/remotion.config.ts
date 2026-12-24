import {Config} from '@remotion/cli/config';

// Remotion manages its browser by default. An existing compatible browser may
// be selected explicitly; no machine-specific path or certificate bypass.
const browser = process.env.REMOTION_BROWSER_EXECUTABLE;
if (browser) Config.setBrowserExecutable(browser);
Config.setVideoImageFormat('png');
Config.setOverwriteOutput(true);

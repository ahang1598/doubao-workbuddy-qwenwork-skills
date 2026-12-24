import { Config } from "@remotion/cli/config";

// 渲染输出：H.264 / 1080p 由 Composition 决定，这里只设编码质量
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setCodec("h264");
Config.setPixelFormat("yuv420p");

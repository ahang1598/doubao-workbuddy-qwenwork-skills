# WebView 壳集成相机/相册（Android 原生）

适用：H5 的 `<input type="file">` 在 WebView 内无法选择图片、拍照或取消后无法重开。浏览器同一页面可用是原生集成问题的线索，还应结合回调、日志和复现确认；不因此自动修改网页。

## 0. 动代码前确认

- 核对 Activity 为 Java 还是 Kotlin、Gradle 为 Groovy 还是 Kotlin DSL，沿用原语言与 API。
- 分开记录类全限定名、namespace、最终 applicationId（含 flavor/buildType 后缀）。namespace 决定生成代码命名空间，类的 package 不必都等于它；applicationId 决定安装身份，`getPackageName()` 返回此身份。不要为“同步包名”改变用户约定的安装身份。
- 核对已有 AndroidX 依赖、Manifest 合并结果、文件实际目录与现有共享范围，能保留的不要扩大。

## 1. 权限与网络按调用方式决定

- 直接使用 Camera/CameraX 才按对应 API 处理 CAMERA 声明与运行时授权。只委托外部相机 `ACTION_IMAGE_CAPTURE` 且未声明 CAMERA 时，不默认新增 CAMERA；若已有声明则检查授权，否则可能抛 SecurityException。
- 系统文件选择器（如 ACTION_GET_CONTENT/OPEN_DOCUMENT）或 Photo Picker 走返回 URI 授权，不默认增加全库读取或 WRITE_EXTERNAL_STORAGE。直接读取媒体库时，才按 API/targetSdk 处理实际需要的媒体权限及拒绝分支。
- 不为修复上传默认开启明文网络。确有 HTTP 需求时核对地址、targetSdk 与网络安全配置，优先仅允许所需域名；不改已正常工作的 H5、URL 或缓存策略。

## 2. FileProvider 与路径

相机输出文件使用可授权的 content URI，避免把 file URI 传给外部应用。Manifest provider 示例（已有 provider 时修改原配置）：

```xml
<provider
    android:name="androidx.core.content.FileProvider"
    android:authorities="${applicationId}.fileprovider"
    android:exported="false"
    android:grantUriPermissions="true">
    <meta-data
        android:name="android.support.FILE_PROVIDER_PATHS"
        android:resource="@xml/file_paths" />
</provider>
```

调用方 authority（例如 `getPackageName() + ".fileprovider"`）应与该变体的最终配置逐字匹配。沿用现有后缀约定，不必强改成示例后缀。

示例使用 `app/src/main/res/xml/file_paths.xml`；按实际模块、变体与资源名，核对合并后的 meta-data 引用可解析并覆盖实际文件目录。仅当照片确实放在 `getCacheDir()/capture/` 时，可使用：

```xml
<?xml version="1.0" encoding="utf-8"?>
<paths>
    <cache-path name="capture" path="capture/" />
</paths>
```

照片在其他应用专属目录时按实际位置选择映射，不叠加无关的 external/files/cache 根目录或 `path="."`。通过 Intent 给目标临时读写 URI 授权，保留已有适配；不要扩大共享范围来掩盖目录不匹配。

## 3. 文件选择回调生命周期

- 确认设置了 `WebChromeClient.onShowFileChooser`；仅设置 WebViewClient 不处理文件选择。
- 接管请求后保留 `ValueCallback<Uri[]>`，成功回传 URI 数组，取消/失败回传 null。集中完成本次请求：先取出并清空保存的回调与状态，再调用回调，防止重入或重复完成。只处理匹配的请求码/launcher，不吞掉无关结果。
- 检查菜单取消、相机/相册返回、文件准备失败、外部 Activity 启动失败与权限拒绝（如适用）是否都能结束请求；随后应可再次打开。不仅检查 RESULT_OK。不要用清空状态来吞掉尚在进行中的另一个请求。
- 拍照 `EXTRA_OUTPUT` 常无返回 data，按本次拍照输出 URI 取结果；选图按选择器返回 URI 取结果，避免沿用上次 cameraUri。单选/多选遵循原需求。
- 取消/失败时可清理本次自建且不再使用的照片临时文件；成功结果供 WebView 消费时保留可读性，不清整目录或删除用户原图。进程重建等生命周期扩展按用户范围处理。
- 自定义 JS 桥确有使用时才核对桥名和 `@JavascriptInterface`，不为文件选择自动引入桥。

## 4. 构建与安装

- 不同最终 applicationId 通常可并存；分别核对 authority、启动组件等冲突，不以卸载另一身份作为前提。
- 同 ID 覆盖更新须签名兼容、versionCode 不低于已安装版；同版调试重装可用 `adb install -r`，不必为本地同版修复强制涨号。商店发布按发布渠道的递增要求处理，versionName 是显示信息。
- debug 包通常由工具链自动调试签名，并非无需签名；release 使用既定正式签名，不替换或导出密钥。签名冲突先确认目标 ID、安装来源与证书，优先用匹配签名重建，不默认卸载清数据或绕过安全拦截。
- 按请求在原仓库执行对应构建；安装、冷启动与功能复验仍需授权设备。构建成功不能替代运行验收。

## 5. 交付与针对性复验

交付实际修改文件或补丁，说明应用路径、已做检查和剩余验证；完整替换代码时标清需要配置的真实位置，不强制附未改变项目的大表。

选中/拍照成功、菜单取消、外部界面取消、失败后重开为相关回归分支，按实际改动选择。核对 H5 显示的是文件名还是图片，验收应符合页面真实行为；同时保留安装身份、接口与共享范围。

# Vendored barcode and PNG parsers

- jsQR 1.4.0, Apache-2.0, https://github.com/cozmo/jsQR ; official npm tarball SHA-256 `b5299b37917a1fe7a8cab9dd5cc6b8accf82663add80abe5bf7761a921cc6602`; registry SHA-512 integrity verified. See `jsqr-1.4.0-LICENSE.txt`.
- pngjs 7.0.0, MIT, https://github.com/pngjs/pngjs ; official npm tarball SHA-256 `c4b71873d48a692dd5eeb1dcb62185c7aafe40f2180c7cc7f30ec71e89a080be`; registry SHA-512 integrity and bundled files verified. The 12 bundled files are the synchronous parser's transitive closure. See `pngjs-7.0.0/LICENSE.txt`.

The application uses these locally in a bounded subprocess. A readable QR is not proof of its authority, expiration or group type; decoded content is not logged or returned.

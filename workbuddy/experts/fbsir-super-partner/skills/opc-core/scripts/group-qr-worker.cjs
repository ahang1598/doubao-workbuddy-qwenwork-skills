'use strict';
// Private bounded subprocess: inspect the original's decoded pixels, never print payload.
const fs=require('node:fs');
const parsePng=require('./vendor/pngjs-7.0.0/parser-sync.js');
const jsQR=require('./vendor/jsqr-1.4.0.cjs');
try {
 const data=fs.readFileSync(0);
 if(data.length<8||data.length>34000000)throw Error('input_invalid');
 const image=parsePng(data,{checkCRC:true});
 if(!Number.isInteger(image.width)||!Number.isInteger(image.height)||image.width<21||image.height<21||image.width>4096||image.height>4096||image.width*image.height>4194304||!image.data||image.data.length!==image.width*image.height*4)throw Error('image_invalid');
 const rgba=Uint8ClampedArray.from(image.data);
 // Composite transparency onto the white background used for display.
 for(let i=0;i<rgba.length;i+=4){const a=rgba[i+3];if(a!==255){rgba[i]=Math.round((rgba[i]*a+255*(255-a))/255);rgba[i+1]=Math.round((rgba[i+1]*a+255*(255-a))/255);rgba[i+2]=Math.round((rgba[i+2]*a+255*(255-a))/255);rgba[i+3]=255;}}
 const result=jsQR(rgba,image.width,image.height,{inversionAttempts:'attemptBoth'});
 if(!result||!Array.isArray(result.binaryData)||result.binaryData.length<1||result.binaryData.length>4096)throw Error('qr_not_detected');
 process.stdout.write('{"qr_detected":true}');
} catch {process.stdout.write('{"qr_detected":false}');process.exitCode=1;}

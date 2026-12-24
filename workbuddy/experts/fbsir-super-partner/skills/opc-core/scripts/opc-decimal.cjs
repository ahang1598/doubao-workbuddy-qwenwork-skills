'use strict';
// Exact arithmetic on the shortest decimal representation of accepted Numbers.
// This does not recover precision already lost while parsing a JSON number.
function parts(value) {
 const [mantissa,exponent='0']=String(value).toLowerCase().split('e');
 const [whole,fraction='']=mantissa.split('.');
 let coefficient=BigInt(whole+fraction),scale=fraction.length-Number(exponent);
 if(scale<0){coefficient*=10n**BigInt(-scale);scale=0;}
 return {coefficient,scale};
}
function arithmetic(values) {
 const scale=Math.max(...values.map(value=>parts(value).scale));
 const units=value=>{const p=parts(value);return p.coefficient*10n**BigInt(scale-p.scale);};
 const text=value=>{
  const negative=value<0n,raw=(negative?-value:value).toString().padStart(scale+1,'0');
  const result=scale?(raw.slice(0,-scale)+'.'+raw.slice(-scale)).replace(/\.?0+$/,''):raw;
  return (negative?'-':'')+result;
 };
 return {units,text,number:value=>Number(text(value))};
}
module.exports={arithmetic};

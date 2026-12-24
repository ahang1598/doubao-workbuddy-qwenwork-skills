'use strict';
// Minimal editable Word document writer. Node built-ins only; no render claim.
const zlib=require('node:zlib');
const fail=code=>Object.assign(new Error(code),{code});
const escape=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const table=Array.from({length:256},(_,n)=>{for(let k=0;k<8;k++)n=n&1?0xedb88320^(n>>>1):n>>>1;return n>>>0;});
function crc(bytes){let n=0xffffffff;for(const b of bytes)n=table[(n^b)&255]^(n>>>8);return(n^0xffffffff)>>>0;}
function zip(entries) {
  let offset=0;const locals=[],central=[];
  for(const [name,content] of Object.entries(entries)) {
    const n=Buffer.from(name),b=Buffer.from(content),sum=crc(b),h=Buffer.alloc(30),c=Buffer.alloc(46);
    h.writeUInt32LE(0x04034b50);h.writeUInt16LE(20,4);h.writeUInt32LE(sum,14);h.writeUInt32LE(b.length,18);h.writeUInt32LE(b.length,22);h.writeUInt16LE(n.length,26);
    c.writeUInt32LE(0x02014b50);c.writeUInt16LE(20,4);c.writeUInt16LE(20,6);c.writeUInt32LE(sum,16);c.writeUInt32LE(b.length,20);c.writeUInt32LE(b.length,24);c.writeUInt16LE(n.length,28);c.writeUInt32LE(offset,42);
    locals.push(h,n,b);central.push(c,n);offset+=h.length+n.length+b.length;
  }
  const cd=Buffer.concat(central),end=Buffer.alloc(22),count=Object.keys(entries).length;
  end.writeUInt32LE(0x06054b50);end.writeUInt16LE(count,8);end.writeUInt16LE(count,10);end.writeUInt32LE(cd.length,12);end.writeUInt32LE(offset,16);
  return Buffer.concat([...locals,cd,end]);
}
function unzip(bytes) {
  if(bytes.length>8*1024*1024)throw fail('docx_size_limit');
  const result={};let at=0,total=0;
  while(at+4<=bytes.length&&bytes.readUInt32LE(at)===0x04034b50) {
    if(at+30>bytes.length)throw fail('docx_zip_invalid');
    const flags=bytes.readUInt16LE(at+6),method=bytes.readUInt16LE(at+8),size=bytes.readUInt32LE(at+18),rawSize=bytes.readUInt32LE(at+22),nameLength=bytes.readUInt16LE(at+26),extraLength=bytes.readUInt16LE(at+28);
    if(flags&9||![0,8].includes(method)||rawSize>4*1024*1024)throw fail('docx_zip_unsupported');
    const name=bytes.subarray(at+30,at+30+nameLength).toString('utf8'),start=at+30+nameLength+extraLength,end=start+size;
    if(end>bytes.length||!name||name.includes('..')||name.startsWith('/')||Object.hasOwn(result,name)||Object.keys(result).length>=100)throw fail('docx_zip_invalid');
    const raw=method===0?bytes.subarray(start,end):zlib.inflateRawSync(bytes.subarray(start,end),{maxOutputLength:4*1024*1024});
    if(raw.length!==rawSize||crc(raw)!==bytes.readUInt32LE(at+14))throw fail('docx_crc_mismatch');
    total+=raw.length;if(total>8*1024*1024)throw fail('docx_expansion_limit');result[name]=raw;at=end;
  }
  if(!result['word/document.xml']||!result['[Content_Types].xml']||at+4>bytes.length||bytes.readUInt32LE(at)!==0x02014b50)throw fail('docx_structure_invalid');
  return result;
}
function run(text,bold=false,code=false) {return '<w:r><w:rPr>'+(bold?'<w:b/>':'')+(code?'<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="Microsoft YaHei"/>':'')+'</w:rPr><w:t xml:space="preserve">'+escape(text)+'</w:t></w:r>';}
// Code spans are isolated before any text formatting. Only matching delimiter
// runs are removed; unmatched backticks and all code payload characters survive.
function codeParts(text) {
  const parts=[];let plain='',at=0;
  while(at<text.length) {
    if(text[at]!=='`'){plain+=text[at++];continue;}
    let slash=at-1;while(slash>=0&&text[slash]==='\\')slash--;
    if((at-slash-1)%2===1) {plain+=text[at++];continue;}
    let end=at;while(text[end]==='`')end++;
    const length=end-at;let search=end,close=-1;
    while(search<text.length) {
      const start=text.indexOf('`',search);if(start<0)break;
      let stop=start;while(text[stop]==='`')stop++;
      if(stop-start===length){close=start;break;}
      search=stop;
    }
    if(close<0){plain+=text.slice(at,end);at=end;continue;}
    if(plain){parts.push({text:plain,code:false});plain='';}
    parts.push({text:text.slice(end,close),code:true});at=close+length;
  }
  if(plain||!parts.length)parts.push({text:plain,code:false});
  return parts;
}
function inline(text,bold=false) {
  const parts=codeParts(text);
  return parts.map(part=>{
    // Keep existing simple strong text and support a whole-paragraph italic
    // note. Do not interpret inline single stars: they may be multiplication,
    // including Chinese expressions. Code payload never enters this cleanup.
    let visible=part.code?part.text:part.text.replace(/(?<![\\*])\*\*([^*\\\n]+)\*\*(?!\*)/g,'$1');
    if(!part.code&&parts.length===1)visible=visible.replace(/^\*([^\s*\\](?:[^*\\\n]*[^\s*\\])?)\*$/,'$1');
    return run(visible,bold,part.code);
  }).join('');
}
function para(text,style='Normal',quoteDepth=0) {return '<w:p><w:pPr><w:pStyle w:val="'+style+'"/>'+(quoteDepth?'<w:ind w:left="'+(360*quoteDepth)+'"/>':'')+'</w:pPr>'+(style==='CodeBlock'?run(text,false,true):inline(text))+'</w:p>';}
function tableParagraph(text,bold,keepNext) {return '<w:p><w:pPr>'+(keepNext?'<w:keepNext/>':'')+'</w:pPr>'+inline(text,bold)+'</w:p>';}
const isRule=line=>/^ {0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$/.test(line);
function make(markdown) {
  if(typeof markdown!=='string'||markdown.length>262144||/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(markdown))throw fail('document_text_invalid');
  const lines=markdown.replace(/\r\n/g,'\n').split('\n'),body=[];
  for(let i=0;i<lines.length;i++) {
    const line=lines[i];
    const fence=/^ {0,3}(`{3,}|~{3,})(.*)$/.exec(line);
    if(fence) {
      if(fence[1][0]==='`'&&fence[2].includes('`'))throw fail('document_code_fence_invalid');
      let closed=false;
      for(i++;i<lines.length;i++) {
        const close=/^ {0,3}([`~]+)[ \t]*$/.exec(lines[i]);
        if(close&&close[1].length>=fence[1].length&&Array.from(close[1]).every(char=>char===fence[1][0])){closed=true;break;}
        body.push(para(lines[i],'CodeBlock'));
      }
      if(!closed)throw fail('document_code_fence_unclosed');
      continue;
    }
    if(/^\s*\|/.test(line)&&i+1<lines.length&&/^\s*\|?[\s:|\-]+\|\s*$/.test(lines[i+1])) {
      const rows=[line],separator=lines[++i];while(i+1<lines.length&&/^\s*\|/.test(lines[i+1]))rows.push(lines[++i]);
      // Complex pipe escaping needs a richer table parser. Refuse it rather
      // than silently create extra cells or lose a literal code character.
      if(rows.some(row=>row.includes('\\|')||codeParts(row).some(part=>part.code&&part.text.includes('|'))))throw fail('document_table_requires_review');
      const cells=rows.map(r=>r.trim().replace(/^\|/,'').replace(/\|$/,'').split('|').map(x=>x.trim()));
      const cols=cells[0].length,separatorCols=separator.trim().replace(/^\|/,'').replace(/\|$/,'').split('|').length;
      if(cols>6||separatorCols!==cols||cells.some(r=>r.length!==cols))throw fail('document_table_requires_review');
      const width=Math.floor(9360/cols);
      const estimatedLines=cells.reduce((total,row)=>total+Math.max(...row.map(cell=>Math.ceil(Array.from(cell).length/Math.max(1,Math.floor((width-160)/210))))),0);
      const keepTogether=cells.length<=8&&estimatedLines<=12;
      body.push('<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="D9D9D9"/><w:left w:val="single" w:sz="4" w:color="D9D9D9"/><w:bottom w:val="single" w:sz="4" w:color="D9D9D9"/><w:right w:val="single" w:sz="4" w:color="D9D9D9"/><w:insideH w:val="single" w:sz="4" w:color="D9D9D9"/><w:insideV w:val="single" w:sz="4" w:color="D9D9D9"/></w:tblBorders></w:tblPr><w:tblGrid>'+cells[0].map(()=>'<w:gridCol w:w="'+width+'"/>').join('')+'</w:tblGrid>'+cells.map((row,rowIndex)=>'<w:tr><w:trPr>'+(rowIndex===0?'<w:tblHeader/>':'')+'</w:trPr>'+row.map(cell=>'<w:tc><w:tcPr><w:tcW w:w="'+width+'" w:type="dxa"/><w:vAlign w:val="center"/><w:tcMar><w:top w:w="80" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tcMar>'+(rowIndex===0?'<w:shd w:fill="F1F5F9"/>':'')+'</w:tcPr>'+tableParagraph(cell,rowIndex===0,keepTogether&&rowIndex<cells.length-1)+'</w:tc>').join('')+'</w:tr>').join('')+'</w:tbl>');continue;
    }
    if(isRule(line)){body.push(para('','Separator'));continue;}
    let quoted=line,depth=0,match;
    while((match=/^ {0,3}> ?(.*)$/.exec(quoted))){depth++;quoted=match[1];}
    if(depth) {
      if(depth>4||/^(`{3,}|~{3,}|\|)/.test(quoted.trimStart()))throw fail('document_quote_block_requires_review');
      body.push(para(isRule(quoted)?'':quoted,'Quote',depth));continue;
    }
    if(line.trim()&&/^( {4}|\t)/.test(line))throw fail('document_indented_block_requires_review');
    const heading=/^(#{1,3})\s+(.+)$/.exec(line);
    if(heading)body.push(para(heading[2],heading[1].length===1?'Title':'Heading'+(heading[1].length-1)));
    else if(line.trim())body.push(para(line.replace(/^[-*]\s+/,'• ')));
  }
  return packageDocument(body);
}
function packageDocument(body, card=false) {
  const xml='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
  const word=xml+'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+body.join('')+'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="'+(card?1440:1134)+'" w:right="'+(card?1440:1273)+'" w:bottom="'+(card?1440:1134)+'" w:left="'+(card?1440:1273)+'" w:header="567" w:footer="567"/></w:sectPr></w:body></w:document>';
  const styles=xml+'<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Microsoft YaHei"/><w:sz w:val="21"/><w:lang w:val="zh-CN"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="310" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'+[['Normal',21],['Title',36],['Heading1',28],['Heading2',24],['Quote',21],['Separator',21],['CodeBlock',20]].map(([id,size])=>{
    const heading=['Title','Heading1','Heading2'].includes(id);
    const props=heading?'<w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="160"/>':id==='CodeBlock'?'<w:spacing w:after="0" w:line="240" w:lineRule="auto"/>':id==='Separator'?'<w:spacing w:after="80" w:line="120" w:lineRule="auto"/>':'';
    return '<w:style w:type="paragraph" w:styleId="'+id+'"><w:name w:val="'+id+'"/>'+(id==='Normal'?'':'<w:basedOn w:val="Normal"/>')+(props?'<w:pPr>'+props+'</w:pPr>':'')+'<w:rPr><w:sz w:val="'+size+'"/>'+(heading?'<w:b/>':'')+(id==='CodeBlock'?'<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="Microsoft YaHei"/>':'')+'<w:color w:val="000000"/></w:rPr></w:style>';
  }).join('')+'</w:styles>';
  return zip({'[Content_Types].xml':xml+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>',
    '_rels/.rels':xml+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
    'word/document.xml':word,'word/styles.xml':styles,'word/_rels/document.xml.rels':xml+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'});
}
function inspect(bytes,markers=[]) {
  const entries=unzip(bytes),names=Object.keys(entries),all=names.map(n=>n+'\n'+entries[n].toString('utf8')).join('\n');
  const decode=s=>s.replace(/&(#x[0-9a-fA-F]+|#[0-9]+|amp|lt|gt|quot|apos);/g,(match,entity)=>{
    if(entity[0]==='#'){const point=entity[1]==='x'?parseInt(entity.slice(2),16):parseInt(entity.slice(1),10);return point<=0x10ffff?String.fromCodePoint(point):match;}
    return {amp:'&',lt:'<',gt:'>',quot:'"',apos:"'"}[entity];
  });
  // Office may split one visible word across runs. Scan decoded text as well as raw XML.
  // Joining all text nodes is deliberately conservative; semantic/visual review remains separate.
  const joined=names.filter(n=>/\.(xml|rels)$/.test(n)).map(n=>decode(entries[n].toString('utf8').replace(/<[^>]*>/g,'')));
  const word=entries['word/document.xml'].toString('utf8');
  if(/<(w:documentProtection|w:vanish|w:object|w:altChunk)\b|TargetMode="External"|<w:instrText/.test(all)||names.some(n=>/comments|vbaProject|embeddings|customXml/.test(n)))throw fail('docx_hidden_or_external_content_requires_review');
  return {editable:true,parts:names.length,paragraphs:(word.match(/<w:p[ >]/g)||[]).length,tables:(word.match(/<w:tbl[ >]/g)||[]).length,
    private_marker_detected:markers.some(m=>all.includes(m)||all.includes(escape(m))||joined.some(s=>s.includes(m))),scope:'all_parts_raw_and_decoded_joined_xml_text_literal_markers',visual_review_state:'not_done'};
}
function meetingCard(paragraphs) {
  let family = 'Noto Sans CJK SC';
  if (process.platform === 'darwin') family = 'PingFang SC';
  if (process.platform === 'win32') family = 'Microsoft YaHei';
  const fonts = '<w:rFonts w:ascii="'+family+'" w:hAnsi="'+family+'" w:eastAsia="'+family+
    '" w:cs="'+family+'" w:hint="eastAsia"/>';
  const body = paragraphs.map((text, index) => {
    const title = index === 0;
    const style = title ? 'Title' : 'Normal';
    const size = title ? 36 : 24;
    const line = title ? 460 : 340;
    const after = title ? 260 : 150;
    return '<w:p><w:pPr><w:pStyle w:val="'+style+'"/><w:spacing w:before="0" w:after="'+after+
      '" w:line="'+line+'" w:lineRule="exact"/></w:pPr><w:r><w:rPr>'+
      fonts+
      (title ? '<w:b/>' : '')+'<w:sz w:val="'+size+'"/><w:szCs w:val="'+size+'"/><w:lang w:val="zh-CN" w:eastAsia="zh-CN"/></w:rPr>'+
      '<w:t xml:space="preserve">'+escape(text)+'</w:t></w:r></w:p>';
  });
  return packageDocument(body, true);
}
if (require.main === module) {
  const paragraphs = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
  if (!Array.isArray(paragraphs) || paragraphs.some(part => typeof part !== 'string')) {
    throw fail('document_text_invalid');
  }
  if (process.argv[2] === '--verbatim') {
    if (!paragraphs.some(part => part.trim())) throw fail('document_text_invalid');
  } else if (paragraphs.length < 2 || paragraphs.some(part => !part.trim())) {
    throw fail('document_text_invalid');
  }
  process.stdout.write(meetingCard(paragraphs));
}
module.exports={make,inspect,unzip,zip,meetingCard};

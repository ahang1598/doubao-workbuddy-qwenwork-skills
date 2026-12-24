import {TYPE} from './typography.js';
// Optional style references: callers must select an ID; nothing selects a style for a film.
// Map palette roles to the actual film layers; structures/motifs are choices, not shot scripts.
// Built-ins use visible color grounds; project-authored definitions may follow explicit user art direction.
export const CARDS={
  sc09:{id:'sc09',name:'瑞士网格与几何变奏',
    palette:{bg:'#f5f3ec',ink:'#202127',panel:'#e3e7ed',muted:'#55566c',
      accent:'#3025a4',accent2:'#d4d1e9',grid:'rgba(32,33,39,.10)'},
    fontCandidates:{display:'"Archivo","Montserrat",sans-serif',body:'"Montserrat",sans-serif',
      label:'"Inter",sans-serif',hand:'"Playfair Display",serif'},
    line:{width:1,quality:'math-curve',notes:'spirograph内摆线/同心圆/原子轨道'},
    shape:['由主体轮廓提取的模数','纸艺锐片','等距立方体','点阵网格'],
    texture:['平涂','网点/线网格','纸感'],
    composition:{align:'left',grid:'swiss',negativeSpace:.4},
    motifs:['不规则蓝形','网格层叠方块','循环星花','交织轨道','spirograph螺旋','排版字墙','空间立方体','纸艺折片','缠绕曲线花'],
    structure:'motif循环变奏：先建立少量母题，再快速复现与重组，数量服从内容'},

  sc10:{id:'sc10',name:'粗字节奏与符号拼贴',
    palette:{bg:'#f3f5c6',ink:'#25231f',panel:'#e8d6c3',muted:'#5a5046',
      accent:'#347720',accent2:'#ff7a1a',pop:'#b01860',cool:'#334ca0'},
    fontCandidates:{display:'"Anton","Archivo",sans-serif',body:'"Inter",sans-serif',
      label:'"Inter",sans-serif',hand:'"Playfair Display",serif'},
    line:{width:3,quality:'bold-radial'},
    shape:['实际主题素材的切片','字板','有语义的符号','重叠色块'],
    texture:['拼贴','meme网点','图像切片'],
    composition:{align:'left',grid:'collage',negativeSpace:.18},
    motifs:['实际主题角色/物件','跨句保留的字板','由动作产生的拼贴痕迹'],
    structure:'先确定字组与素材谁作用于谁，再用遮挡、尺度与密度组织读序；素材数量由句意决定'},

  sc11:{id:'sc11',name:'糖果歌词与轨道母题',
    palette:{bg:'#f3c2e5',ink:'#3d2441',panel:'#e5dff6',muted:'#6e4567',
      accent:'#5146ba',accent2:'#99366f',soft:'#babbf9',pale:'#f5e7f7'},
    fontCandidates:{display:'"Archivo","Anton",sans-serif',body:'"Inter",sans-serif',
      label:'"Inter",sans-serif',hand:'"Playfair Display",serif'},
    line:{width:2,quality:'orbit-stripe'},
    shape:['白色圆球','3D传送带卡片','山峦波浪','文字墙','斜条纹'],
    texture:['柔渐变','卡片表面','由实际光源形成的地面反射'],
    composition:{align:'left',grid:'marquee',negativeSpace:.3},
    motifs:['球+轨道+字腔','传送带卡片','文字墙','关键词轮廓','山峦'],
    structure:'选与句意相关的一个可追踪对象或字组，按段落改变它与字腔、路径、容器的关系；配色随实际转折发展'},

  sc12:{id:'sc12',name:'暖金插画与字形框中画',
    palette:{bg:'#f4dfb3',ink:'#49351c',panel:'#e8bc72',muted:'#725635',
      accent:'#a34a28',accent2:'#825e17',cool:'#3d6095',paper:'#fff5df'},
    fontCandidates:{display:'"Anton","Archivo",sans-serif',body:'"Inter",sans-serif',
      label:'"Inter",sans-serif',hand:'"Caveat",cursive'},
    line:{width:2,quality:'bold-letterform'},
    shape:['大字框','手比框/心形框','星形爆炸框','块面遮挡'],
    texture:['分层插画色块','纸面与染色','局部受光'],
    composition:{align:'left',grid:'frame-in-frame',negativeSpace:.25},
    motifs:['字中嵌画','文字重复','块面转场','眼神与高光响应'],
    assets:'需要精细角色时按镜头能力准备实际资产，适合生图时调用当前可用图像能力；代码角色可按目标画法保留',
    structure:'巨型主词为构图主体，插画嵌入字形/手势/心形遮罩并参与空间动作'},

  sc13:{id:'sc13',name:'透视UI与空间叙事',
    palette:{bg:'#dcebe4',ink:'#243e4a',panel:'#c2d8d5',muted:'#48616c',
      accent:'#b64532',accent2:'#87518e',dark:'#24313b'},
    fontCandidates:{display:'"Archivo","Anton",sans-serif',body:'"Inter",sans-serif',
      label:'"Bebas Neue",sans-serif',hand:'"Playfair Display",serif'},
    line:{width:2,quality:'perspective-rain'},
    shape:['本片实际任务的工作面','有内容身份的容器','场景路标','必要的操作部件'],
    texture:['程序网点/可选插画','UI拟物','透视空间'],
    composition:{align:'left',grid:'perspective',negativeSpace:.22},
    motifs:['与任务/句意对应的空间入口','同一对象在工作面间的交接','内容与操作留下的痕迹'],
    structure:'先连通任务或句意，再按当前观察对象组织透视、局部提起与焦点接管；读内容时保可读姿态'},

  sc14:{id:'sc14',name:'像素世界与糖果编舞',
    palette:{bg:'#fcf5f7',ink:'#3c2945',panel:'#e6dcef',muted:'#674e72',
      accent:'#ff5fd0',accent2:'#9b8cff',green:'#7ee05a',warm:'#2b2720'},
    fontCandidates:{display:'"Archivo",sans-serif',body:'"Inter",sans-serif',
      label:'"Bebas Neue",sans-serif',pixel:'monospace',hand:'"Caveat",cursive'},
    line:{width:2,quality:'radial-swirl'},
    shape:['asterisk旋转风车','棒棒糖螺旋','圆形画中画','星形框','方块人','钻石'],
    texture:['程序像素场景','平涂糖果MG'],
    composition:{align:'center',grid:'pip-grid',negativeSpace:.2},
    motifs:['风车/螺旋/放射转场','画中画卡片','像素字','星形'],
    structure:'代码控制方块场景、角色与镜头；圆/星形窗重组空间，放射转场连接真实动作'},
};

// Composition rules are context-sensitive; cards do not enforce one universal look.
export const STRATEGIES=[
  '先定内容、主体机制，再定色板、字体角色、网格与材料；实际画面检验令牌',
  '色彩有主次，强调色数量服从风格；整段配色弧线关联情绪或叙事转折',
  '选择与主题相关的母题，保持身份、变奏并兑现；不是随机重复装饰',
  '文字、遮罩、框中画可成为主体行为；保证关键句和结论的可读停留',
  '几何、排版、空间与程序角色由代码实现；图像在造型或材料有收益时引入',
  '对齐、留白与密度服务当前焦点；浅底配深字，局部暗色用于结构；用户另定画法时用项目令牌验证实际输出',
];

export function card(id, definitions=CARDS) {
  if (typeof id !== 'string' || !id || !definitions || typeof definitions !== 'object' || Array.isArray(definitions)) {
    throw new TypeError('card(id, definitions) requires an explicit style ID and valid style definitions');
  }
  if (!Object.hasOwn(definitions, id)) throw new Error(`Unknown style card: ${id}`);
  const source = definitions[id];
  if (!source || typeof source !== 'object' || Array.isArray(source) || (source.id !== undefined && source.id !== id)) {
    throw new TypeError(`Invalid project style card: ${id}`);
  }
  const design = structuredClone(source);
  design.id = id;
  if (design.fonts !== undefined && (!design.fonts || typeof design.fonts !== 'object' || Array.isArray(design.fonts))) {
    throw new TypeError(`Invalid project font roles: ${id}`);
  }
  design.fonts ??= {};
  // Resolve only roles actually read, after the project's font initialization.
  for (const [role, component] of Object.entries({display:'display', body:'ui', label:'mono', hand:'hand', pixel:'mono'})) {
    if (!Object.hasOwn(design.fonts, role)) {
      Object.defineProperty(design.fonts, role, {enumerable:true, configurable:true, get:()=>TYPE.FAMILY[component]});
    }
  }
  return design;
}

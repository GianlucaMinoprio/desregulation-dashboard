// Build-time plates. Coordinates are in 1200 × 630 print pixels. Each plate pairs
// an existing engraving with a foreground cutout; the two approved prints are assets.
function storyAlt(e) { return storyPlate(e).alt; }
function storyCover(e) {
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext('2d');
  const { print } = storyPlate(e, ctx);
  if (!print) throw Error(`Use approved JPEG: ${e.slug}`);
  ctx.lineJoin = ctx.lineCap = 'round';
  ctx.fillStyle = '#fbfaf6';
  ctx.fillRect(0, 0, 1200, 630);
  print();
  return canvas;
}

function storyPlate(e, ctx) {
  const paper = '#fbfaf6', navy = '#0c3964', blue = '#13518c', sky = '#c7e5f3', gold = '#ffd064', brass = '#d89529';
  const [plane, building, bus, shop, ship, health] = [0, 1, 2, 3, 4, 5];
  function engraving(id, x, y, w) {
    const img = motifs[id];
    ctx.save();
    ctx.globalCompositeOperation = 'multiply';
    ctx.drawImage(img, x, y, w, w * img.naturalHeight / img.naturalWidth);
    ctx.restore();
  }
  function at(x, y, angle, draw, scale = 1) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.scale(scale, scale);
    draw();
    ctx.restore();
  }
  // A paper stroke behind the fill keeps the silhouettes clear where they overlap.
  function ink(p, fill, edge, width) {
    if (edge) {
      ctx.lineWidth = width;
      ctx.strokeStyle = edge;
      ctx.stroke(p);
    }
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill(p);
    }
  }
  function shape(d, fill, edge, w = 18) { ink(new Path2D(d), fill, edge, w); }
  function line(d, color = gold, w = 9) { shape(d, null, color, w); }
  function box(x, y, w, h, r, color, edge, width = 18) {
    const p = new Path2D();
    p.roundRect(x, y, w, h, r);
    ink(p, color, edge, width);
  }
  function dot(x, y, r, color, edge, width = 18) {
    const p = new Path2D();
    p.arc(x, y, r, 0, Math.PI * 2);
    ink(p, color, edge, width);
  }
  function mark(text, x, y, size, color = gold) {
    ctx.fillStyle = color;
    ctx.font = `700 ${size}px Instrument`;
    ctx.textAlign = 'center';
    ctx.fillText(text, x, y);
  }
  function tick(x, y, r) {
    dot(x, y, r, gold, paper, 12);
    at(x, y, 0, () => line('M-24 1l17 17 32-36', navy, 11), r / 45);
  }
  function coin(x, y, r) {
    dot(x, y, r, gold, paper, 14);
    dot(x, y, r * .81, null, brass, 4);
    mark('$', x, y + r * .42, r * 1.22, navy);
  }
  function capsule(x, y, angle, color = blue, scale = 1) {
    at(x, y, angle, () => {
      box(-124, -57, 248, 114, 57, color, paper);
      shape('M0-57H67a57 57 0 0 1 0 114H0Z', gold);
      line('M-99-13Q-90-34-66-34H-33', sky, 8);
    }, scale);
  }
  function certificate() {
    box(-144,-182,288,364,16,navy,paper);
    box(-125,-162,250,324,6,null,sky,4);
    line('M-70-117H70',gold,14);
    line('M-87-66H87M-87-34H87M-87-2H39',sky,8);
  }
  function wheel(x, y, r = 35) {
    dot(x,y,r,navy,paper,12);
    dot(x,y,r * .49,sky);
    dot(x,y,r * .23,blue);
  }
  function pin(x,y) {
    at(x,y,0,() => {
      shape('M0 88C-15 68-67 16-67-22A67 67 0 0 1 67-22C67 16 15 68 0 88Z',gold,paper);
      dot(0,-22,27,navy);
    });
  }
  function container(x,y,color) {
    box(x,y,262,113,6,color,paper,14);
    for (let i=19;i<260;i+=25) box(x+i,y+12,7,89,3,color===gold?brass:navy);
    box(x+8,y+6,246,4,2,color===gold?paper:sky);
  }
  function gear(x,y,r,color) {
    at(x,y,0,() => {
      const p = new Path2D();
      for(let i=0;i<12;i++) {
        for (const [offset,radius] of [[-.5,98],[-.3,98],[-.21,125],[.21,125],[.3,98]]) {
          const a = Math.PI * (i+offset) / 6;
          p.lineTo(Math.cos(a)*radius,Math.sin(a)*radius);
        }
      }
      p.closePath();
      ink(p,color,paper,16);
      dot(0,0,70,color===gold?brass:navy);
      dot(0,0,54,color);
      dot(0,0,34,paper);
    },r/125);
  }
  function pear(x,y,angle,scale,color) {
    at(x,y,angle,() => {
      line('M0-105Q-2-157 22-179',paper,31);
      line('M0-105Q-2-157 22-179',navy,14);
      shape('M3-130Q-5-200-94-185Q-74-118 3-130Z',blue,paper,12);
      shape('M0-119C68-119 45-58 91-5C161 80 92 158 0 151C-92 158-161 80-91-5C-45-58-68-119 0-119Z',color,paper);
      line('M-72 73Q-88 43-60 8',color===gold?paper:sky,12);
      dot(52,73,6,color===gold?brass:blue);
      dot(73,51,5,color===gold?brass:blue);
      dot(42,44,4,color===gold?brass:blue);
    },scale);
  }

  const plates = {
    'pagar-sin-sube': ['Una tarjeta de pago sin contacto delante de un colectivo.'],
    'permiso-de-viaje': ['Dos pasaportes de distinto tamaño delante de un avión que despega.'],
    'alquileres': ['Una llave dorada con un llavero en forma de casa delante de un edificio.', () => {
      engraving(building,114,8,664);
      at(792,326,-.19,() => {
        shape('M-36-35H34V85H77V132H36V159H74V203H36L0 238L-36 204Z',gold,paper);
        line('M-14 25V193',brass,7);
        dot(0,-76,99,gold,paper);
        box(-36,-20,70,65,0,gold);
        dot(0,-105,32,navy);
      });
      at(606,383,-.18,() => {
        shape('M-143-13L0-143L143-13H112V115H-112V-13Z',blue,paper);
        dot(0,-101,18,sky);
        box(-32,15,64,100,4,gold);
        dot(16,67,6,navy);
      });
      const ring = 'M588 284C546 123 745 70 772 223';
      line(ring,paper,27);
      line(ring,navy,15);
    }],
    'registrar-una-marca': ['Una lupa sobre el símbolo de marca registrada junto a un comercio.', () => {
      engraving(shop,428,4,622);
      at(473,288,-.16,() => {
        line('M87 100L211 255',paper,83);
        line('M87 100L211 255',navy,65);
        line('M133 105L99 134',gold,18);
        dot(0,0,172,navy,paper);
        dot(0,0,149,blue);
        dot(0,0,112,null,gold,12);
        mark('R',0,64,180);
      });
    }],
    'igj-digital': ['Una computadora portátil con una inscripción digital verificada frente a un edificio.', () => {
      engraving(building,369,-9,681);
      at(487,410,-.07,() => {
        box(-209,-163,418,274,21,navy,paper);
        box(-189,-144,378,235,8,blue);
        box(-86,-116,158,181,6,sky);
        line('M-56-76H41M-56-43H41M-56-10H0',blue,10);
        tick(62,28,46);
        shape('M-250 105H250Q250 144 207 144H-207Q-250 144-250 105Z',navy,paper,10);
        box(-51,109,102,11,5,sky);
      });
    }],
    'envios-al-exterior': ['Un paquete con etiqueta de envío y un avión en vuelo.', () => {
      engraving(plane,357,-30,728);
      at(479,374,-.09,() => {
        shape('M-188-112L-20-194L189-132V99L22 202L-188 124Z',navy,paper);
        shape('M-188-112L22-42V202L-188 124Z',blue);
        shape('M-188-112L-20-194L189-132L22-42Z',sky);
        shape('M-116-147L-65-172L119-95V-10L70 16V-69Z',gold);
        shape('M-146-24L-16 21V100L-146 55Z',paper);
        line('M-125 4L-40 34M-125 28L-79 44',navy,8);
      });
    }],
    'receta-digital': ['Un celular con una receta médica junto a un estetoscopio y un mortero.', () => {
      engraving(health,120,5,654);
      at(759,335,.16,() => {
        box(-133,-240,266,480,38,navy,paper);
        box(-115,-219,230,438,23,blue);
        box(-43,-210,86,15,8,navy);
        mark('Rx',0,-30,125);
        line('M-69 20H69M-69 55H34M-69 90H58',sky,10);
        line('M-38 195H38',paper,7);
        tick(103,129,61);
      });
    }],
    'insumos-para-exportar': ['Un rollo de material industrial con una etiqueta de diez años frente a un buque de carga.', () => {
      engraving(ship,372,1,712);
      at(464,366,-.23,() => {
        shape('M-108-158H94A105 158 0 0 1 94 158H-108A105 158 0 0 1-108-158Z',blue,paper);
        for(let i=-78;i<=102;i+=30) line(`M${i}-149q-113 149 0 298`,navy,5);
        shape('M94-158A105 158 0 1 1 94 158A105 158 0 1 1 94-158Z',sky);
        shape('M94-76A49 76 0 1 1 94 76A49 76 0 1 1 94-76Z',navy);
      });
      at(642,448,.28,() => {
        shape('M-102-68L-48-123H48L102-68V112H-102Z',gold,paper,13);
        dot(0,-89,11,navy);
        mark('10',0,22,107,navy);
        mark('AÑOS',0,76,40,navy);
      });
      line('M567 330C583 268 673 294 667 363',navy,8);
    }],
    'servicios-postales': ['Un sobre en movimiento delante de un comercio de barrio.', () => {
      engraving(shop,420,1,632);
      at(527,391,-.2,() => {
        line('M-331-56H-202M-381 4H-200M-297 65H-205',gold,20);
        box(-201,-132,402,264,17,blue,paper);
        shape('M-190 125L0-20L190 125Z',navy);
        shape('M-197-124L-13 25Q0 35 13 25L197-124Z',gold,blue,12);
      });
    }],
    'medicamentos': ['Dos cajas de medicamentos con sus precios en una góndola y un mortero al fondo.', () => {
      engraving(health,370,-13,644);
      at(481,410,0,() => {
        for (const [x,h,c] of [[-183,247,navy],[9,197,blue]]) {
          box(x,62-h,172,h,7,c,paper);
          box(x,62-h,172,37,5,gold);
          capsule(x+86,140-h,-.4,sky,.39);
          line(`M${x+31} 21h102`,sky,9);
          if(h>200) line(`M${x+31} -12h71`,sky,9);
        }
        box(-220,67,440,25,5,navy,paper,9);
        for (const x of [-96,96]) {
          box(x-74,77,148,68,6,gold,paper,9);
          mark('$',x-39,126,45,navy);
          line(`M${x-9} 119h54`,navy,7);
        }
      });
    }],
    'micros': ['Un pasaje con una ruta entre dos puntos delante de un micro.', () => {
      engraving(bus,119,-22,751);
      at(677,423,-.17,() => {
        shape('M-229-115H229V-33A33 33 0 0 0 229 33V115H-229V33A33 33 0 0 0-229-33Z',navy,paper);
        for(let y=-103;y<107;y+=26) line(`M116 ${y}v11`,sky,5);
        for(let y=-79;y<83;y+=13) line(`M147 ${y}h45`,gold,y%2?4:8);
        line('M-158 46H-57C-2 46-81-49-21-49H52',sky,11);
        for(const [x,y] of [[-158,46],[52,-49]]) dot(x,y,20,navy,gold,11);
      });
    }],
    'compras-personales': ['Un frasco con dosificador y un tubo de crema delante de un avión.', () => {
      engraving(plane,363,-17,698);
      at(427,374,-.12,() => {
        line('M0-119V-198H-94L-117-181M-35-198H45',paper,42);
        line('M0-119V-198H-94L-117-181M-35-198H45',navy,26);
        box(-43,-153,86,58,6,gold,paper,10);
        box(-102,-111,204,306,45,blue,paper);
        shape('M0-60C-5-37-52 9-52 47A52 52 0 0 0 52 47C52 9 5-37 0-60Z',sky);
        line('M-43 143H43',gold,9);
      });
      at(595,429,.14,() => {
        shape('M-88-143H88L58 95H-58Z',navy,paper);
        box(-88,-143,176,22,2,gold);
        dot(0,-34,41,gold);
        box(-55,101,110,45,10,blue,paper,10);
      });
    }],
    'financiamiento-colectivo': ['Varias monedas caen en una alcancía frente a un negocio.', () => {
      engraving(shop,463,-6,638);
      at(493,398,-.05,() => {
        const tail = 'M142-9C260-18 191-106 170-60Q160-30 219-42';
        line(tail,paper,27);
        line(tail,navy,14);
        shape('M-177-52L-151-138L-80-105C63-161 189-87 175 25Q171 78 129 108L121 163H66L53 126H-64L-84 163H-138L-143 99Q-178 74-184 50H-224V-22H-190Z',blue,paper);
        line('M-43-78H62',navy,18);
        dot(-121,-15,13,gold);
        dot(-202,12,8,sky);
        coin(-86,-217,42);
        coin(95,-244,48);
        coin(7,-150,36);
      });
    }],
    'exporta-simple': ['Contenedores apilados y una flecha ascendente delante de un buque carguero.', () => {
      engraving(ship,349,-17,745);
      at(433,436,0,() => {
        container(-147,-120,blue);
        container(-178,0,blue);
        container(98,0,gold);
        line('M188-43V-222M126-158L188-222L250-158',paper,50);
        line('M188-43V-222M126-158L188-222L250-158',gold,32);
      });
    }],
    'secundario-del-exterior': ['Un birrete y un diploma enrollado delante de un edificio educativo.', () => {
      engraving(building,412,2,651);
      at(472,323,-.14,() => {
        shape('M-138-64H138V64Q0 135-138 64Z',blue,paper);
        shape('M-244-87L0-185L244-87L0 11Z',navy,paper,14);
        line('M0-87L-186-31V71',gold,12);
        dot(0,-87,17,gold);
        shape('M-196 54H-176L-160 119H-212Z',gold);
        box(-164,123,361,79,39,sky,paper);
        dot(163,162,34,blue);
        dot(163,162,19,sky);
        shape('M-29 172L-51 246L-8 219L26 245L29 168Z',brass);
        box(-42,122,69,82,12,gold);
      });
    }],
    'alimentos-importados': ['Una lata de tomates con un sello de verificación delante de un barco.', () => {
      engraving(ship,398,-2,689);
      at(460,358,-.14,() => {
        box(-139,-186,278,372,26,blue,paper);
        for (const y of [-179,152]) box(-149,y,298,27,11,navy,paper,10);
        dot(-36,21,74,gold);
        dot(36,21,74,gold);
        shape('M0-50L-65-91L-14-79L0-118L12-77L67-95L25-57L72-24L8-39L-43-14L-29-47L-76-44Z',navy);
        line('M-70-3Q-86 10-81 32',paper,10);
        tick(116,113,77);
      });
    }],
    'transporte-de-cargas': ['Un camión con dos remolques y un barco portacontenedores al fondo.', () => {
      engraving(ship,237,0,724);
      at(589,468,0,() => {
        box(-414,30,828,57,8,navy,paper);
        for(const x of [-427,-105]) {
          box(x,-115,304,150,10,blue,paper,13);
          for(let i=20;i<303;i+=29) line(`M${x+i}-94v107`,navy,8);
          wheel(x+50,87); wheel(x+132,87);
        }
        shape('M222 65V-129H345L425-21V65Z',gold,paper,13);
        shape('M251-102H333L391-23H251Z',navy);
        box(251,0,40,11,4,blue);
        wheel(218,87); wheel(356,87);
      }, .84);
    }],
    'maquinaria-usada': ['Dos engranajes de una máquina delante de un buque de carga.', () => {
      engraving(ship,387,-18,712);
      gear(448,346,191,blue);
      gear(710,459,124,gold);
    }],
    'navegacion': ['Un velero de vela dorada navega junto a un buque de carga.', () => {
      engraving(ship,413,6,685);
      at(489,357,-.05,() => {
        shape('M-16-255V75H-205Q-76-55-16-255Z',blue,paper);
        shape('M5-224Q168-105 171 75H5Z',gold,paper);
        shape('M-237 99H226L146 176H-163Z',navy,paper);
        line('M-133 136H111',sky,8);
        line('M-191 207q39-19 78 0t78 0t78 0t78 0t78 0',blue,13);
      });
    }],
    'mercado-de-capitales': ['Un gráfico de barras y una moneda frente a un edificio financiero.', () => {
      engraving(building,146,-3,655);
      at(747,389,-.1,() => {
        for(let i=0;i<4;i++) box(-178+i*96,56-i*61,78,104+i*61,7,i%2?blue:navy,paper,13);
        line('M-177-18L-81-108L-17-91L151-218H80M151-218V-148',paper,42);
        line('M-177-18L-81-108L-17-91L151-218H80M151-218V-148',gold,24);
        coin(-138,88,85);
      });
    }],
    'registro-automotor': ['Un auto y un marcador de ubicación delante de una oficina de registro.', () => {
      engraving(building,137,-10,641);
      at(680,425,0,() => {
        shape('M-241 68V-27L-159-54L-89-139H77L167-48L221-34Q251-32 251 24V68Z',blue,paper);
        shape('M-123-49L-74-114H-9V-49ZM10-114H66L128-49H10Z',sky);
        line('M25-21H54',gold,9);
        box(202,-10,49,23,8,gold);
        wheel(-147,67,56); wheel(153,67,56);
        pin(62,-240);
      });
    }],
    'minerales-exportacion': ['Lingotes de metal refinado delante de un barco de exportación.', () => {
      engraving(ship,373,-20,732);
      function ingot(x,y) {
        at(x,y,0,() => {
          shape('M-115 55L-90-21L-37-59H91L114 12L67 55Z',brass,paper,14);
          shape('M-115 55L-90-21H46L67 55Z',gold);
          shape('M-90-21L-37-59H91L46-21Z','#ffe6a0');
          line('M-71 18H11',brass,9);
        });
      }
      ingot(498,369); ingot(379,493); ingot(621,493);
    }],
    'embarcaciones-registro': ['Una matrícula digital con un ancla en una tableta delante de un barco.', () => {
      engraving(ship,402,-14,702);
      at(436,346,-.17,() => {
        box(-169,-202,338,404,28,navy,paper);
        box(-151,-183,302,351,13,blue);
        dot(0,184,9,sky);
        dot(0,-110,29,null,gold,15);
        line('M0-78V82M-55-52H55M-99 5Q-79 73 0 82Q79 73 99 5M-114 39L-99 5L-68 26M114 39L99 5L68 26',gold,16);
        line('M-89 125H-23M2 125H34',sky,10);
        tick(132,146,68);
      });
    }],
    'depositario-fiel': ['Carpetas de documentos en una caja de archivo delante de un buque.', () => {
      engraving(ship,408,-10,701);
      at(481,405,-.1,() => {
        box(-192,-135,384,247,15,navy,paper);
        for(const [x,y,c] of [[-119,-212,sky],[14,-168,gold]]) {
          box(x,y,121,76,10,c,paper,10);
          box(-165,y+31,330,163,10,c,paper,9);
          box(x+21,y+14,79,6,3,navy);
        }
        box(-194,-65,388,220,11,blue,paper);
        box(-208,-71,416,47,9,navy,paper,10);
        box(-77,21,154,75,8,sky);
        box(-56,40,112,32,16,navy);
      });
    }],
    'auh-acreditacion': ['Una libreta escolar abierta con un corazón y una marca de verificación.', () => {
      engraving(building,365,-5,677);
      at(491,394,-.13,() => {
        box(-233,-121,466,279,16,navy,paper);
        shape('M0-114Q-78-168-215-144V122Q-76 92 0 139Q76 92 215 122V-144Q78-168 0-114Z',sky,paper,12);
        line('M0-106V126',blue,7);
        shape('M-106 48C-246-56-147-127-106-70C-66-127 34-56-106 48Z',blue);
        line('M-140-22H-72M-106-56V12',gold,14);
        line('M43-65H169M43-19H169M43 27H104',blue,10);
        tick(173,87,76);
      });
    }],
    'senasa-circulares': ['Una vaca con una caravana dorada junto a un comercio.', () => {
      engraving(shop,444,1,593);
      at(481,334,-.08,() => {
        for(const side of [-1,1]) {
          ctx.save(); ctx.scale(side,1);
          shape('M73-107Q158-153 151-234Q234-115 122-53Z',gold,paper);
          shape('M107-94Q163-142 254-94Q227 10 116-24Z',blue,paper);
          line('M153-69L206-78',sky,11);
          ctx.restore();
        }
        shape('M-112 132C-115-1-203-164 0-164C203-164 115-1 112 132Z',navy,paper);
        shape('M-57-152Q0-166 57-152L0-18Z',sky);
        for(const x of [-70,70]) dot(x,-9,14,paper);
        box(-121,64,242,135,65,sky,paper,12);
        for(const x of [-52,52]) dot(x,126,16,navy);
        shape('M159-10L194-57L236-10V71H159Z',gold,paper,11);
        dot(195,-19,8,navy);
        line('M181 16V46M194 16V46M211 16V46',navy,6);
      });
    }],
    'oxigeno-medicinal': ['Un tubo de oxígeno medicinal con manómetro junto a un estetoscopio.', () => {
      engraving(health,105,7,668);
      at(717,357,.12,() => {
        line('M0-117V-213M-46-211H46M0-172H109',paper,46);
        line('M0-117V-213M-46-211H46M0-172H109',navy,30);
        line('M-49-216H49',gold,28);
        dot(111,-174,65,navy,paper);
        dot(111,-174,48,sky);
        line('M111-174L132-200',navy,10);
        dot(111,-174,10,blue);
        box(-103,-136,206,350,60,blue,paper);
        box(-102,-13,204,138,4,navy);
        mark('O₂',0,91,112);
        box(-105,179,210,43,12,navy);
      });
    }],
    'bioequivalencia-medicamentos': ['Dos cápsulas y un signo igual junto a un mortero y un estetoscopio.', () => {
      engraving(health,389,-9,657);
      at(465,373,-.27,() => {
        capsule(-4,-121,0,navy,1.24);
        capsule(4,121,Math.PI,blue,1.24);
        line('M-62-15H62M-62 15H62',paper,30);
        line('M-62-15H62M-62 15H62',navy,18);
      });
    }],
    'direccion-biomedicos': ['Un monitor cardíaco junto a un estetoscopio y un mortero.', () => {
      engraving(health,112,-9,657);
      at(690,405,-.08,() => {
        box(-83,-182,166,98,26,navy,paper);
        box(-60,-161,120,60,8,paper);
        box(-203,-136,406,281,28,blue,paper);
        box(-180,-111,360,182,18,navy);
        line('M-150-9H-101L-79-35L-52 19L-21-79L11 38L45-27L67-9H150',gold,12);
        for (const x of [-151,-114,-77]) dot(x,106,11,sky);
        dot(146,106,22,gold);
      });
    }],
    'certificado-aereo': ['Un certificado con un símbolo de infinito delante de un avión que despega.', () => {
      engraving(plane,370,-22,704);
      at(432,363,-.19,() => {
        certificate();
        line('M0 81C-132-75-132 237 0 81S132 237 0 81Z',gold,17);
      });
    }],
    'certificacion-gas': ['Una llama de gas en un documento firmado frente a un edificio.', () => {
      engraving(building,153,-8,654);
      at(750,358,.16,() => {
        box(-154,-200,308,400,17,navy,paper);
        shape('M-12-166C27-109-109-58-74 14C-51 80 71 83 83-5Q91-51 57-95Q57-53 28-43Q53-115-12-166Z',gold);
        shape('M-2 54Q-51 47-25 6L8-36Q1-8 24 4Q51 46-2 54Z',blue);
        line('M-106 146H106',sky,5);
        line('M-92 126C-48 125-19 43-44 78S-93 168-31 117Q-4 84-14 123L29 107L41 121L91 103',gold,9);
      });
    }],
    'senasa-calidad-comercial': ['Dos peras de distinto tamaño y color delante de una verdulería.', () => {
      engraving(shop,399,-13,638);
      pear(430,349,.16,1.32,navy);
      pear(640,447,-.27,.85,gold);
    }],
    'distribucion-productos-medicos': ['Una declaración jurada con una tilde delante de un estetoscopio.', () => {
      engraving(health,118,-8,650);
      at(705,372,-.12,() => {
        certificate();
        tick(168,148,72);
      });
    }]
  };
  if (!Object.hasOwn(plates,e.slug)) throw Error(`Missing illustration: ${e.slug}`);
  const [alt, print] = plates[e.slug];
  return { alt, print };
}
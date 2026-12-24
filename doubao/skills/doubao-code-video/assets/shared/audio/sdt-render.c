// SPDX-License-Identifier: GPL-3.0-or-later
// Offline adapter for the separately bundled, pinned Sound Design Toolkit.
// Contact controllers excite a modal resonator; they are not audio on their own.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "SDTCommon.h"
#include "SDTResonators.h"
#include "SDTControl.h"
#include "SDTLiquids.h"
#include "SDTGases.h"
#include "SDTDCMotor.h"
// Pinned SDTOscillators.c has a separate noise RNG, independent of libc rand.
extern unsigned int seed;

static const json_value *field(const json_value *v, const char *key) {
  if (v && v->type == json_object)
    for (unsigned i=0;i<v->u.object.length;i++)
      if (!strcmp(v->u.object.values[i].name,key)) return v->u.object.values[i].value;
  return NULL;
}
static double number(const json_value *v, double fallback) {
  return !v ? fallback : v->type==json_double ? v->u.dbl : v->type==json_integer ? v->u.integer : fallback;
}
static double param(const json_value *v, const char *k, double f) {return number(field(v,k),f);}
static double curve(const json_value *all, const char *key, double t, double fallback) {
  const json_value *v=field(all,key);
  if (!v || v->type!=json_array || !v->u.array.length) return fallback;
  const json_value *left=v->u.array.values[0];
  if(t<=number(left->u.array.values[0],0)) return number(left->u.array.values[1],fallback);
  for(unsigned i=1;i<v->u.array.length;i++) {
    const json_value *right=v->u.array.values[i];
    double a=number(left->u.array.values[0],0), b=number(right->u.array.values[0],0);
    if(t<=b) return number(left->u.array.values[1],0)+(number(right->u.array.values[1],0)-number(left->u.array.values[1],0))*(t-a)/(b-a);
    left=right;
  }
  return number(left->u.array.values[1],fallback);
}
int main(int argc,char **argv) {
  if(argc!=3) {fprintf(stderr,"Use sdt-render input.json output.f32\n");return 2;}
  json_value *cfg=SDTJSON_read(argv[1]);
  const json_value *mv=field(cfg,"model"), *p=field(cfg,"params"), *controls=field(cfg,"controls"), *modes=field(cfg,"modes");
  if(!cfg||!mv||mv->type!=json_string) return 3;
  const char *model=mv->u.string.ptr;
  double sr=param(cfg,"sampleRate",48000),duration=param(cfg,"duration",1);
  long count=lround(sr*duration);
  if(sr<8000||sr>192000||count<1||count>sr*60) return 4;
  SDT_setSampleRate(sr); seed=(unsigned)param(cfg,"seed",731); srand(seed);
  SDTResonator *r=NULL; SDTScraping *scrape=NULL; SDTRolling *roll=NULL; SDTCrumpling *crumple=NULL;
  SDTBubble *drop=NULL; SDTFluidFlow *flow=NULL; SDTWindFlow *wind=NULL; SDTDCMotor *motor=NULL;
  int impact=!strcmp(model,"impact");
  if(impact||!strcmp(model,"scrape")||!strcmp(model,"roll")||!strcmp(model,"crumple")) {
    if(!modes||modes->type!=json_array||!modes->u.array.length) return 5;
    unsigned nm=modes->u.array.length;
    r=SDTResonator_new(nm,1);
    for(unsigned i=0;i<nm;i++) {
      const json_value *m=modes->u.array.values[i];
      SDTResonator_setFrequency(r,i,param(m,"hz",0));
      SDTResonator_setDecay(r,i,param(m,"decay",0));
      SDTResonator_setWeight(r,i,param(m,"weight",0));
      SDTResonator_setGain(r,0,i,param(m,"gain",0));
    }
    SDTResonator_setFragmentSize(r,1); SDTResonator_setActiveModes(r,nm); SDTResonator_update(r);
  }
  if(!strcmp(model,"scrape")) {
    scrape=SDTScraping_new(); SDTScraping_setGrain(scrape,param(p,"grain",.1));
  } else if(!strcmp(model,"roll")) {
    roll=SDTRolling_new(); SDTRolling_setGrain(roll,param(p,"grain",.1));
    SDTRolling_setDepth(roll,param(p,"depth",.001)); SDTRolling_setMass(roll,param(p,"mass",.1));
  } else if(!strcmp(model,"crumple")) {
    crumple=SDTCrumpling_new(); SDTCrumpling_setFragmentation(crumple,param(p,"fragmentation",.5));
  } else if(!strcmp(model,"drop")) {
    drop=SDTBubble_new(); SDTBubble_setRadius(drop,param(p,"radius",.003));
    SDTBubble_setDepth(drop,param(p,"depth",.6)); SDTBubble_setRiseFactor(drop,param(p,"riseFactor",.1)); SDTBubble_trigger(drop);
  } else if(!strcmp(model,"flow")) {
    flow=SDTFluidFlow_new(64); SDTFluidFlow_setParams(flow,p,0);
  } else if(!strcmp(model,"wind")) {
    wind=SDTWindFlow_new(); SDTWindFlow_update(wind);
  } else if(!strcmp(model,"motor")) {
    motor=SDTDCMotor_new(48000); SDTDCMotor_setParams(motor,p,0); SDTDCMotor_update(motor);
  } else if(!impact) {fprintf(stderr,"Unsupported model\n");return 6;}
  FILE *out=fopen(argv[2],"wb"); if(!out) return 7;
  double surface=0,prev=0,hp=0;
  for(long i=0;i<count;i++) {
    double t=i/sr, force=0, y=0;
    double activity=curve(controls,"activity",t,1);
    double speed=curve(controls,"speed",t,param(p,"speed",.2));
    double pressure=curve(controls,"force",t,param(p,"force",1));
    if(impact) {
      double contact=param(p,"contact",.003);
      if(t<contact) force=pressure*sin(SDT_PI*t/contact);
    }
    if(scrape||roll) {
      // Slowly correlated surface profile, not a new full-amplitude bump per frame.
      surface += .025*(SDT_frand()*2-1-surface);
      if(scrape) {
        SDTScraping_setVelocity(scrape,activity>0?speed:0); SDTScraping_setForce(scrape,pressure*activity);
        force=SDTScraping_dsp(scrape,surface);
      } else {
        SDTRolling_setVelocity(roll,activity>0?speed:0);
        force=activity>0 ? SDTRolling_dsp(roll,surface)*activity : 0;
      }
    }
    if(crumple && activity>0) {
      double v[2]; SDTCrumpling_setCrushingEnergy(crumple,param(p,"energy",.00001)*activity);
      SDTCrumpling_setGranularity(crumple,param(p,"rate",100)*activity/sr); SDTCrumpling_dsp(crumple,v);
      if(v[0]>0) force=sqrt(2*v[0]*param(p,"mass",.002))*sr*(SDT_frand()>.5?1:-1);
    }
    if(r) {SDTResonator_applyForce(r,0,force); SDTResonator_dsp(r);y=SDTResonator_getVelocity(r,0);}
    if(drop) y=SDTBubble_dsp(drop);
    if(flow) {SDTFluidFlow_setAvgRate(flow,curve(controls,"rate",t,param(p,"avgRate",100))*activity); y=SDTFluidFlow_dsp(flow);}
    if(wind) {SDTWindFlow_setWindSpeed(wind,speed*activity);y=SDTWindFlow_dsp(wind);}
    if(motor) {
      SDTDCMotor_setRpm(motor,curve(controls,"rpm",t,param(p,"rpm",1000))*activity);
      SDTDCMotor_setLoad(motor,curve(controls,"load",t,param(p,"load",.2))); y=SDTDCMotor_dsp(motor);
    }
    // Remove physical controller DC without normalizing away action dynamics.
    double filtered=y-prev+exp(-2*SDT_PI*20/sr)*hp;prev=y;hp=filtered;
    float sample=(float)filtered;
    if(!isfinite(sample)||fwrite(&sample,sizeof sample,1,out)!=1) {fclose(out);return 8;}
  }
  fclose(out);
  if(r) SDTResonator_free(r);
  if(scrape) SDTScraping_free(scrape); if(roll) SDTRolling_free(roll); if(crumple) SDTCrumpling_free(crumple);
  if(drop) SDTBubble_free(drop); if(flow) SDTFluidFlow_free(flow); if(wind) SDTWindFlow_free(wind); if(motor) SDTDCMotor_free(motor);
  json_builder_free(cfg);return 0;
}

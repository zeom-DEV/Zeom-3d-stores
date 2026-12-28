// Lampe de table « Sousse » — géométrie paramétrique C++ (skill Saql, MIT)
// Aucune image générée : chaque surface est une règle mathématique.
#include "engine/saql.hpp"
using saql::V;
static const double PI = 3.141592653589793;

// Abat-jour plissé : cône tronqué dont le rayon ondule 24 fois (plis du tissu).
// travel : il se soulève quand on « ouvre » la lampe pour révéler l'ampoule.
static void shade(saql::Scene& s){
  s.patch("shade",192,20,0xE9DCC0,.72,0,V{0,0,0},V{0,.42,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau;
    double r=.46+.34*v + .018*sin(a*24)*(0.4+0.6*v);
    return V{r*cos(a),1.02-.78*v,-r*sin(a)};
  });
  // Liseré supérieur cousu
  s.patch("shade_top",128,4,0xC9A24B,.5,.35,V{0,0,0},V{0,.42,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau, r=.462+.012*sin(a*24)+.006*cos(v*PI);
    return V{r*cos(a),1.035-.03*v,-r*sin(a)};
  });
  // Liseré inférieur
  s.patch("shade_bottom",128,4,0xC9A24B,.5,.35,V{0,0,0},V{0,.42,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau, r=.80+.018*sin(a*24)+.006*cos(v*PI);
    return V{r*cos(a),.255-.03*v,-r*sin(a)};
  });
}

void product(saql::Scene& s){
  shade(s);
  // Ampoule sphère, verre chaud (révélée quand l'abat-jour se soulève)
  s.patch("bulb",64,32,0xFFD9A0,.18,0,V{0,0,0},V{0,0,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau, t=(0.05+0.90*v)*PI;
    return V{.17*sin(t)*cos(a),.62+.19*cos(t),-.17*sin(t)*sin(a)};
  });
  // Douille laiton
  s.patch("socket",48,6,0xB08A3E,.3,.85,V{0,0,0},V{0,0,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau, r=.075+.008*sin(v*PI*4);
    return V{r*cos(a),.46-.16*v,-r*sin(a)};
  });
  // Tige laiton brossé
  s.patch("stem",32,4,0xC9A24B,.28,.9,V{0,0,0},V{0,0,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau;
    return V{.035*cos(a),.32-.78*v,-.035*sin(a)};
  });
  // Pied dôme en noyer tourné
  s.patch("base",96,24,0x6E4525,.42,.05,V{0,0,0},V{0,0,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau;
    double r=.10+.34*sin(pow(v,.75)*PI*.62);
    return V{r*cos(a),-.44-.34*v,-r*sin(a)};
  });
  // Dessous feutre
  s.patch("felt",64,2,0x2E2A26,.9,0,V{0,0,0},V{0,0,0},V{1,0,0},0,[](double u,double v){
    double a=u*saql::tau, r=.40*(1-v)+.02*v;
    return V{r*cos(a),-.785,-r*sin(a)};
  });
}

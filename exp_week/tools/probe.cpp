#include "campus.h"
#include "top.h"
#include <cassert>
#include <algorithm>
#include <iostream>
#include <set>
#include <utility>
int main(){
 auto state = SEED;
 TopK<Candidate> heap(PLACES);
 unsigned last = 0;
 for (unsigned i = 1; i <= PEOPLE; ++i) {
   const Candidate student{i, normalScore(state)};
   const int count = heap.replaced;
   const auto cutoff = heap.data.empty() ? Candidate{} : heap.data.front();
   if (i == 8165) {
     assert(cutoff.id == 2935 && cutoff.scoreCents == 9459 && student.scoreCents == 9634);
     assert(heap.data[1].id == 4524 && heap.data[3].id == 3250);
   }
   heap.offer(student);
   if (heap.replaced != count) last = i;
   if (i == 8165) {
     assert(heap.data[1].id == 3250 && heap.data[3].id == 679 && heap.data[8].id == 8165);
     assert(heap.data[0].id == 4524 && heap.data[0].scoreCents == 9518);
     std::cout << "A2 replacement " << heap.replaced << " in=" << i
               << " out=" << cutoff.id << " new cutoff=" << heap.data[0].id << '\n';
   }
 }
 heap.finish();
 assert(last == 8165 && heap.replaced == 67 && heap.data[9].id == 4524 && heap.data[4].id == 8165);
 auto g=loadGraph();
 auto r=search(g);matchPairs(r);
 int hist[5]={};
 std::set<std::pair<unsigned,unsigned>> masks;
 std::set<std::vector<int>> singles;
 std::set<std::pair<std::vector<int>,std::vector<int>>> pairs;
 auto used=[](const Path& p){
  for(std::size_t i=1;i<p.nodes.size();++i)
    if((p.nodes[i-1]==4&&p.nodes[i]==6)||(p.nodes[i-1]==6&&p.nodes[i]==4))return true;
  return false;
 };
 for(const auto& s:r.singles){
   ++hist[std::count_if(s.nodes.begin(),s.nodes.end(),[](int v){return v<4;})];
   if(!used(s))singles.insert(s.nodes);
 }
 for(const auto& p:r.pairs){
   masks.emplace(p.first.mask,p.second.mask);
   if(!used(p.first)&&!used(p.second))pairs.emplace(p.first.nodes,p.second.nodes);
 }
 assert(hist[2]==7&&hist[3]==21&&hist[4]==17&&masks.size()==8);
 for(int i:{1,2,8,9}) {
  const auto& p=r.pairs.at(static_cast<std::size_t>(i));
  std::cout<<"B2 pair "<<i+1<<" masks "<<p.first.mask<<" "<<p.second.mask<<'\n';
 }
 for(int v:{4,6}){
  auto& a=g.adj[v];a.erase(std::find(a.begin(),a.end(),10-v));
 }
 auto z=search(g);matchPairs(z);
 assert(z.singles.size()==10&&z.pairs.size()==4&&singles.size()==10&&pairs.size()==4);
 for(const auto& s:z.singles)assert(singles.count(s.nodes));
 for(const auto& p:z.pairs)assert(pairs.count({p.first.nodes,p.second.nodes}));
 std::cout<<"gates 2/3/4: "<<hist[2]<<" "<<hist[3]<<" "<<hist[4]<<"; mask pairs="<<masks.size()<<"; closed road 4-6: all remaining routes and pairs matched\n";
}

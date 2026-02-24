---
title: 来谈谈英伟达的Blackwell
author: zartbot
date: 2026-02-02
source: https://mp.weixin.qq.com/s/98ZQMDXNQyZo1lfEAOekpQ
---

**本文发布时间：2026-02-02**

# 来谈谈英伟达的Blackwell

Blackwell B100/B200的发布，有很多人来问我，先随手写一点吧，等最后架构出来了再写个详细的

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahOzDLgMz2BoeFZC03k1XAfM4zuvPJXIvu8icX7sQ8UFandK5ARR8kxxQ/640?wx_fmt=png&from=appmsg#imgIndex=0)

让我想起英伟达在7年前ISCA2017的一篇论文《MCM-GPU: Multi-Chip-Module GPUs for Continued Performance Scalability》[1]

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahqjDL79TC3dribJ9vXpvQXQPLnkkxLGKFbr53JEVic74iaSKL9pOxCNquA/640?wx_fmt=png&from=appmsg#imgIndex=1)

内部的互联结构如下，这是一个类似于NUMA的结构，论文里也探讨了L1.5 Cache的架构

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahLfzpBwKNoJ193c8KLLUlyUVsngRa8ICbfZbicp2OwfZbaahKzFR4Ymw/640?wx_fmt=png&from=appmsg#imgIndex=2)

具体的Blackwell架构等白皮书出来后再做一个详细的分析，对于前几代的架构，可以参考这个系列

  


[**》--〉GPU架构演化历史[从1980年SGI到2022英伟达H100]**](https://mp.weixin.qq.com/mp/appmsgalbum?__biz=MzUxNzQ5MTExNw==&action=getalbum&album_id=2538479717163761664&token=655423231&lang=zh_CN#wechat_redirect)**  〈--《**

  


英伟达的整个架构演进是一个小步快走的模式，2017年的Ampere架构中，增加了TensorCore，同时也增加了NVLink switch的能力，然后为了Blackwell这些MCM的架构演进，在A100中也分离了两块L2 Cache

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahqoYIMRWBsZwFxyIMkQIy7Gtlxib7iaq8WoXJL53CzzJBJa4ibqW8F79PQ/640?wx_fmt=png&from=appmsg#imgIndex=3)

从性能对比来看，NVLink带宽继续翻倍，显存也因为dual die可以放8块HBM3e，这样带宽和容量上让AMD的优势瞬间消失了。

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahSBvdhxCOZx9JwB2GDIkE0Dn53vn4Aa3LNSciaEG3mvNsxic3PN4dcgRQ/640?wx_fmt=png&from=appmsg#imgIndex=4)

**抛开FP4这些指标看，就FP8/FP16 Tensorcore的性能来看，两个Die 实际性能提升了2.27倍(2250/990TFLOPS)，也就是说平均每个Die来看只提升了13.5% 看样子后续单芯片算力增长有些乏力了。**

当然最关注的还是GB200，主要是对搜广推这些现实可以落地变现的业务，还有生物制药/材料科学这些AI4Science价值巨大

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahE8kUNtMbyiabAltQbfcnk4xzlzyXZYKnEZSLbLmQgUcBkaibn6ToMebg/640?wx_fmt=png&from=appmsg#imgIndex=5)

GB200可以构成一个NVL72的机架，隐约又看到些IBM Z16这些大型机的味道

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahDoeKvE2icBFekKgK0GrBcrRKZ8aGaSbO2UQRl9LDjddkKecmHb5xXtA/640?wx_fmt=png&from=appmsg#imgIndex=6)![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahKgWJXDwRxYNrLonw6C45gScd5HELtGfdzY1JqWXBZBK5piboDHt3caQ/640?wx_fmt=png&from=appmsg#imgIndex=7)

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiah1aBSIg4P4B5vUL6icQs7MHz36oMoibdxiaGVveBTABfS6TjIQYqbaynjQ/640?wx_fmt=png&from=appmsg#imgIndex=8)大量的NVLink铜缆，布线真有趣，又有一点思科在2003年左右开始搞CRS Multi-Chassis的感觉，是不是过一两年，英伟达还要搞一个Blackwell Chassis 和Fabric Chassis？搞互联系统的人这些事情门清。

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahjysicUoTtpzR90rcCrs0wIavdSJKhpv43lpqg1ia7gtybKOyq7ZBEL2A/640?wx_fmt=png&from=appmsg#imgIndex=9)

NVLink Switch性能也翻了一倍，用上了224G Serdes？

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahFFlarzJldz26GiclmrSdhBJPnTSU2qTyB4Dn7ge3adONR6n4TObtkfQ/640?wx_fmt=png&from=appmsg#imgIndex=10)

如果要谈一些感受，看到GB200有一些30年前，SGI Reality Engine的感觉，熟悉的配方

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahpGdH8Ckbfme77icFwrPrvwoF0eK3mY6ic6zJrpopPMlKAefwTa9B6IEg/640?wx_fmt=png&from=appmsg#imgIndex=11)

然后也是大机柜来堆。。至于CX8的网卡，已经不支持以太网了，单独跟IB一起卖。以太网上还是BF3。

# 结论

对于Transformer这样既有Compute Bound又有Memory Bound的算子，然后内存墙影响越来越大时，出现类似的NUMA结构，然后又开始在互联架构上做文章。但似乎2层NVSwitch堆叠的576卡方案没有一个云厂商为它买单，当然这一次Blackwell里面也增加了RAS，也在可靠性上有所改观，而NVSwitch 2层组网的方案稳定性，我一直持怀疑态度。

而这一次的变革，或许使得整个架构上逐渐又走向分布式系统的架构，或许又会有“飞天5K”这样的故事再一次发生。而另一方面Scale-Out RDMA网络和Scale-Up NVLink网络地位也会因为NVLink Switch越来越强而发生更本性的变化，还记得Meta的论文么？

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahic4Hplg0PrTzww2Cia0vTb53B2iaVn2JrgBFozrMRONbytXLrOkQm1LUA/640?wx_fmt=png&from=appmsg#imgIndex=12)

本质上又回到一个经典的问题

![图片](https://mmbiz.qpic.cn/sz_mmbiz_png/9v5mpBibQrkhpPzmdiajgUItKjvZRRDKiahatib2icuoibGJu5tcMGfMpWuhcjR9U3Bl7LLP9WjSm7O0uI8SutD9VRibg/640?wx_fmt=png&from=appmsg#imgIndex=13)

其实真的能够很好的把这两块吃透的人太少了，以至于很多会议上我都懒得开口多说几句....多层NVLink组网下的Fabric设计上，拓扑结构上，心里有了答案，笑而不语。 

  


不过又是一个激动人心，又逐渐遇到瓶颈的年代。看到CUDA，有一点点的想起了1997年的Glide 3D，还有买STB的3Dfx。历史还会再次重演么？  


  


  


当然我坚信的是：算法是最后终结这次变革的唯一稻草，而AGI能够真正到来，一定是有新的数学引入，范畴论为纲，而代数几何/代数拓扑的一些很优雅的结论很可能是降低算力需求，避免幻觉的出路。

  


》--〉[大模型的数学基础](https://mp.weixin.qq.com/mp/appmsgalbum?__biz=MzUxNzQ5MTExNw==&action=getalbum&album_id=3210156532718403586#wechat_redirect)〈--《  


  


参考资料[1]

MCM-GPU: Multi-Chip-Module GPUs for Continued Performance Scalability: https://research.nvidia.com/sites/default/files/publications/ISCA_2017_MCMGPU.pdf

  


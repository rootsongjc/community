---
title: Istio
description: 从一次服务调用出发，读懂服务网格里的控制平面、数据平面和流量管理。
tags: [云原生, 服务网格]
weight: 30
draft: false
aliases: [/themes/istio/]
cover: cover.png
cover_alt: 节点之间由多条蓝色弧线相连。
links:
  - label: Istio 基础教程
    url: https://jimmysong.io/zh/book/istio-handbook/
    note: 从服务网格的来由、基本概念到流量管理。
  - label: Istio 架构解析
    url: https://jimmysong.io/zh/book/istio-handbook/concepts/istio-architecture/
    note: 结合架构图，比较 Sidecar 和 Proxyless 模式的请求路径。
  - label: 深入理解 Istio
    url: https://jimmysong.io/zh/book/istio-in-depth/
    note: 几米宋参与编写的进阶实战书，主站收录图书信息和公开阅读资料。
  - label: Istio 最佳实战
    url: https://jimmysong.io/zh/book/istio-in-action/
    note: 几米宋参与翻译，主站收录书目、译者介绍和读书笔记。
relationship:
  type: none
---

几米宋早期使用和推广 Istio，并在 ServiceMesher 社区参与服务网格交流。这里保留教程、书目和勘误入口。

## 一条路由规则，谁来执行？

把下发配置的路径和处理请求的路径分开画。在 Sidecar 部署里，先找到控制平面，再沿着请求看两端的代理。读架构图时可以问自己，换一种部署方式，哪几步会变？

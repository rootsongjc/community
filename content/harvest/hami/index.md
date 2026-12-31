---
title: HAMi
description: 在 Kubernetes 里，多个任务怎么共享一张 GPU？从显存和算力请求读到设备分配。
tags: [云原生, GPU 调度]
weight: 40
draft: false
aliases: [/themes/hami/]
cover: cover.png
cover_alt: 一块 GPU 芯片分成三块色区，三条线路连接到各自的工作负载。
links:
  - label: HAMi 手册
    url: https://jimmysong.io/zh/book/hami-handbook/
    note: 几米宋编写的实战指南，从 Kubernetes 的 GPU 资源管理读到 HAMi 的部署、调度和运维。
  - label: 资源请求与分配
    url: https://jimmysong.io/zh/book/hami-handbook/basic-usage/
    note: 对照推理任务的示例，理解如何声明显存和算力，以及这些请求怎样分配到设备上。
  - label: GPU 利用率正在“失灵”：AI 基础设施需要重新定义效率
    url: https://jimmysong.io/zh/blog/beyond-gpu-utilization-productive-gpu-hours/
    note: 从参与 HAMi 社区的经历出发，讨论 GPU 共享、作业排队与数据通路各自解决的问题。
relationship:
  type: none
---

几米宋曾长期参与 HAMi 开源社区，并在个人主站写下《HAMi 手册》和 GPU 资源管理相关文章。欢迎补充案例或勘误。

## 两个推理任务，可以共用一张 GPU 吗？

先看每个任务请求了多少显存和算力，再沿着「声明资源、选择设备、运行时限制」这条线读下去。可以从手册里的双模型推理示例开始，分别看清 Pod 请求了什么，以及调度和运行阶段各自做了什么。

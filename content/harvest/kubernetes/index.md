---
title: Kubernetes
description: 一个 Pod 迟迟没有就绪，从哪里查起？沿着它的生命周期理解容器、探针和调度。
tags: [云原生, 容器编排]
weight: 20
draft: false
aliases: [/themes/kubernetes/]
cover: cover.png
cover_alt: 一组放在方格底板上的蓝色立方体。
links:
  - label: Kubernetes 架构与生态
    url: https://jimmysong.io/zh/book/kubernetes-handbook/
    note: 从云原生基础读到集群架构、资源管理和应用部署。
  - label: Pod 的生命周期
    url: https://jimmysong.io/zh/book/kubernetes-handbook/pod/pod-lifecycle/
    note: 对照 Pod 阶段、容器状态和探针，分清运行和就绪。
relationship:
  type: none
---

几米宋早期参与 Kubernetes 社区，从实际使用出发编写了《Kubernetes 架构与生态》。这里保留手册和章节入口。

## Pod 显示 Running，为什么流量还没过来？

读到这个问题时，可以先把 Pod 的阶段和就绪状态分开看。再回到应用配置里，找出就绪探针检查的路径。书中的「Pod 的生命周期」把这几处线索串了起来。

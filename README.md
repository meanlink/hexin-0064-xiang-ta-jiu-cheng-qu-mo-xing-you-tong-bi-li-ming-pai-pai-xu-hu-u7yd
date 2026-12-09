# 巷塔 · 旧城区模型邮筒比例铭牌排序互借

松街邮路讲习组给缩比模型配陈列铭牌。旧纸簿只按名称选，底座孔形和展示年代不一定对应；借走的原线刻签被重复领用，反向拓片也曾误当回库依据。巷塔连接码头年代、底座几何、历史比较签和刻槽拓片，允许暂借实物给下一轮缩比陈列。模型和测量均为模拟数据。

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:18493/health
docker compose exec -T backend python -m scripts.seed_demo
```

网关 18493、FastAPI 19493、数据库 17993。查看 `/openapi.json`。账号为 admin、operator、viewer，密码为用户名后加 `-hexin-demo`。操作员查展具后发起推荐和借用，管理员独立查拓片，旁观者只查状态。登录使用 `POST /auth/login`。

1. 09:00 查 `/plate-shelf`，识别借出状态。
2. 给老河埠模型 `BOX-F8` 提交 `/scale-postboxes/BOX-F8/plate-search`。
3. worker 计算并保存合适的候选。肩宽超过 65 mm 或圆孔形不兼容的牌不参与得分。
4. 09:20 在 `/plate-searches/{id}/checkout` 登记铭牌 `PLATE-A` 的实物刻槽 `NOTCH-A` 并借出。并行演示组无法领同一块。
5. 10:10 通过 `/plate-loans/{id}/rubbings` 登记管理员读出的刻槽、清晰度与正反。反向拓片留档但借用仍生效。
6. 同一牌的清晰正向拓片通过，原牌回库，下一组可以使用。

史料比较使用同一对照标准下的年代差、孔距差、是否同孔形和是否本地。逻辑回归对比较特征及符号反例拟合相对排序，固定求解。实际孔距和孔形先做硬约束。SQL、模型和状态见 `backend/migrations`、`backend/domain`。五服务为 Nginx、FastAPI、worker、PostgreSQL、Redis。本地安装依赖后可用 `uvicorn main:app` 和 `python -m core.queue_worker`，配置见 `.env.example`。MIT License。

## 联展两柜配牌

种子世界含联展两柜：主柜 `BOX-F8`（老河埠邮路模型，1930 年、底座 65 mm、圆孔）与副柜 `BOX-F9`（西栅联展邮亭，1930 年、底座 62 mm、圆孔），架上共 40 块牌。两柜都看中 `PLATE-A` 时，主柜凭优先级取首选 `PLATE-A`（约 0.990 分），副柜改取剩余首选 `PLATE-B`（约 0.265 分，掉分显著）。

尺度不变：宽度适配特征用相对跨度差 `|mount_mm-width_mm| / max(mount_mm, width_mm)`（`domain/pair_features.py`）。模型与铭牌一同放大一倍时，该特征逐位不变，逻辑回归重拟合结果确定，因此翻制前后每块牌的分数、淘汰原因与配给完全相同；肩宽超限、孔形不符仍在得分前硬淘汰。

联展单接口（操作员/管理员可写，任意登录角色可查）：

```sh
# 两柜同时配牌：一次请求在一个事务内完成排序、冲突裁决与两块牌的借用登记
curl -fsS -X POST http://127.0.0.1:18493/interchange-orders \
  -H "Authorization: Bearer $OPERATOR_TOKEN" -H 'Content-Type: application/json' \
  -d '{"order_no":"LX-2026-0909-01","main_model_code":"BOX-F8","secondary_model_code":"BOX-F9"}'
# 中断后按联展单查询/重试：同一 order_no 返回原配牌（HTTP 200, replayed=true），不重复记借用
curl -fsS http://127.0.0.1:18493/interchange-orders/LX-2026-0909-01 -H "Authorization: Bearer $TOKEN"
curl -fsS http://127.0.0.1:18493/scale-postboxes -H "Authorization: Bearer $TOKEN"
```

- 请求体也接受 `models:["BOX-F8","BOX-F9"]`（顺序为主柜、副柜）以及 `primary_model_code`/`second_model_code`、`order`/`order_number`/`idempotency_key` 等别名；等价路径还有 `/interchange/orders`、`/joint-orders`、`/plate-allocations`。
- 同步计算并落库，40 块牌两柜配牌实测约 40–90 ms（含模型拟合与候选写入），满足提交到结果可查不超过 150 ms。
- 冲突裁决：主柜先取自己排名最高的在架可配牌；副柜在排除主柜已取牌与所有在借牌后取首选。并发由单号咨询锁（同单重试串行）、选中牌行锁、在借复查与 `plate_loans` 上 `state='out'` 的部分唯一索引共同保证同一物理牌不会被两柜或两单重复占用；跨单竞争自动换事务重试。
- 全有或全无：若任一柜没有可配的剩余牌（余牌凑不齐两柜），返回 `409`，不建单、不写借用、不占用任何牌；补齐牌后用同一 `order_no` 重试即可成功。
- 响应的 `allocations`（及 `main`/`secondary`）给出每柜的 `search_id`、`plate_code`、`score`、`rank_position`、`loan_id`、`checkout_notch`，并内嵌该柜全部 40 块牌的候选分数；联展单产生的借用同样可用 `POST /plate-loans/{loan_id}/rubbings` 走管理员拓片核验与回库流程。


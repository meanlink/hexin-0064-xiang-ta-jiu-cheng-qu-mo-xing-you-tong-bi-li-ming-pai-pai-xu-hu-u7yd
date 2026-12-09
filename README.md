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

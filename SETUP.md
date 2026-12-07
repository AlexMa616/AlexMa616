# AlexMa616 GitHub Profile 部署说明

## 1. 创建同名仓库
在 GitHub 上新建一个**公开仓库**：`AlexMa616/AlexMa616`。

## 2. 配置 `PROFILE_TOKEN`（用于统计组织仓库与私有仓库提交量）
GitHub Actions 默认的 `GITHUB_TOKEN` 只能访问当前仓库，无法读取你在 `flagos-ai/*` 等外部组织仓库或私有仓库的完整 Commits 提交量。按以下步骤配置 PAT：

1. 打开 GitHub **Settings -> Developer settings -> Personal access tokens -> Tokens (classic)**。
2. 点击 **Generate new token (classic)**，勾选权限：
   - `repo`（完整仓库读取权限，用于统计私有/组织仓库提交）
   - `read:org`（读取所属组织贡献）
   - `read:user`（读取个人基础统计）
3. 复制生成的 Token。
4. 进入仓库 `AlexMa616/AlexMa616` -> **Settings -> Secrets and variables -> Actions -> New repository secret**：
   - Name 填：`PROFILE_TOKEN`
   - Secret 填：刚才复制的 Token

## 3. 推送代码并触发工作流
将本地目录内容推送到 `AlexMa616/AlexMa616` 的 `main` 分支后：
1. 进入仓库的 **Actions** 标签页。
2. 分别手动点击运行一次（**Run workflow**）：
   - `Generate Contribution Snake`
   - `Update GitHub Overview Cards`
   - `Update Featured Project Cards`
3. 等待大约 1 分钟运行完成，回到 `https://github.com/AlexMa616` 即可看到完整效果。

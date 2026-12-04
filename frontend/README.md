# 前端（Vue 3 + Vite）

## 第七次作业：班级作业提交板

当前实现是一个纯前端的作业提交板，全部逻辑写在单文件组件 `src/App.vue` 里，不拆组件、不依赖后端。

### 功能

- **页头**：标题、课程信息、当天日期（`toLocaleDateString('zh-CN')`）、`v-html` 渲染的固定提示、外链（`:href` + `target="_blank"`）
- **统计**：总人数 40，已提交 / 未提交 / 完成率（百分比取整）；按作业类型（个人主页 / 聊天机器人 / 其他）分别计数，全部由列表经 `computed` 派生
- **进度条**：`:style="{ width: rate + '%' }"` 控制宽度，`:class` 对象语法切换 `doing` / `done` 配色
- **状态文案**：`v-if / v-else-if / v-else` 分三种情况；另用 `v-show` 控制"已有人提交"提示
- **表单**：学号、姓名、项目地址（`v-model.trim`，必填）、作业类型 `<select v-model>`、备注（`maxlength="100"` + `{{ form.note.length }}/100` 字数）
- **校验**：必填项为空时在对应字段下方显示提示，且不添加记录；提交成功后清空表单与提示
- **列表**：`v-for` + `:key="record.id"`；显示学号、姓名、可点击的项目地址、类型徽标、备注（有才显示）；单条删除、`confirm` 后清空、空列表显示「暂无提交记录」
- **样式**：`<style scoped>` 卡片布局，最大宽度 720px 居中，窄屏自适应；输入框有 focus 效果、按钮有 hover 效果

### 启动

    cd frontend
    npm install
    npm run dev

浏览器打开 <http://localhost:5173>。

所有记录只保存在内存中，刷新页面即清空——本次不要求持久化，也不接后端接口。

### 说明

- 工程由 `npm create vue@latest` 生成，创建时选项全选 No（无 TypeScript / Router / Pinia / 测试 / ESLint）。
- `src/assets/main.css` 只保留 reset 与页面底色，组件样式都写在 `App.vue` 的 scoped 样式里。

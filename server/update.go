package server

import (
	"sync"
)

// 重启通道：备份恢复（system_backup.go）等需要"退出并由守护脚本重新拉起"的
// 流程共用。原在线自更新链路已移除——本构建不指向任何上游仓库，升级由
// 运维在宿主机手动完成（替换镜像 tag / 二进制后重启容器）。
//
// 重启不由本进程完成：进程以 ExitRestart 退出，由守护脚本（start.sh /
// start.bat，Docker 下是 ENTRYPOINT）重新拉起。

// ExitRestart 是"请守护进程重新拉起我"的退出码（EX_TEMPFAIL）。
const ExitRestart = 75

// restartCh 在"请退出重启"被请求后关闭，main 收到后以 ExitRestart 退出。
var (
	restartOnce sync.Once
	restartCh   = make(chan struct{})
)

// RestartRequested 返回一个在"请退出并让守护进程重新拉起我"时关闭的 channel。
func RestartRequested() <-chan struct{} { return restartCh }

func requestRestart() { restartOnce.Do(func() { close(restartCh) }) }

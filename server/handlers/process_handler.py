"""
进程操作处理器
"""
import os
import psutil


class ProcessHandler:
    """进程操作处理器"""

    @staticmethod
    def list_processes():
        """
        获取进程列表
        :return: 进程列表数据
        """
        try:
            processes = []
            current_user = psutil.Process().username()  # 获取当前用户

            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'status', 'username']):
                try:
                    pinfo = proc.info
                    proc_username = pinfo['username'] or 'N/A'

                    # 判断是否有权限（同用户或当前是管理员）
                    can_operate = False
                    try:
                        # 尝试判断是否可以操作
                        if proc_username == current_user:
                            can_operate = True
                        elif os.name == 'nt':  # Windows
                            import ctypes
                            can_operate = ctypes.windll.shell32.IsUserAnAdmin() != 0
                        else:  # Linux/Mac
                            can_operate = os.geteuid() == 0
                    except:
                        can_operate = False

                    processes.append({
                        'pid': pinfo['pid'],
                        'name': pinfo['name'] or 'Unknown',
                        'cpu_percent': round(pinfo['cpu_percent'] or 0, 1),
                        'memory_percent': round(pinfo['memory_percent'] or 0, 1),
                        'status': pinfo['status'] or 'unknown',
                        'username': proc_username,
                        'can_operate': can_operate  # ⭐ 新增：是否可操作
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue

            # 按CPU使用率排序（降序）
            processes.sort(key=lambda x: x['cpu_percent'], reverse=True)

            return {
                'status': 'ok',
                'count': len(processes),
                'processes': processes
            }

        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def kill_process(pid):
        """
        结束指定进程
        :param pid: 进程ID
        :return: 结果
        """
        try:
            pid = int(pid)
            proc = psutil.Process(pid)
            proc_name = proc.name()

            # 尝试温和终止
            proc.terminate()

            # 等待进程结束（最多3秒）
            try:
                proc.wait(timeout=3)
            except psutil.TimeoutExpired:
                # 如果超时，强制结束
                proc.kill()

            return {
                'status': 'ok',
                'message': f'进程 {proc_name} (PID: {pid}) 已结束'
            }

        except psutil.NoSuchProcess:
            return {'status': 'error', 'message': f'进程 {pid} 不存在'}
        except psutil.AccessDenied:
            return {'status': 'error', 'message': f'没有权限结束进程 {pid}'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @staticmethod
    def get_process_detail(pid):
        """
        获取进程详细信息
        :param pid: 进程ID
        :return: 进程详情
        """
        try:
            pid = int(pid)
            proc = psutil.Process(pid)

            # 获取详细信息
            with proc.oneshot():
                detail = {
                    'pid': proc.pid,
                    'name': proc.name(),
                    'status': proc.status(),
                    'cpu_percent': round(proc.cpu_percent(interval=0.1), 1),
                    'memory_percent': round(proc.memory_percent(), 1),
                    'memory_info': {
                        'rss': proc.memory_info().rss,  # 物理内存
                        'vms': proc.memory_info().vms  # 虚拟内存
                    },
                    'create_time': proc.create_time(),
                    'username': proc.username() if hasattr(proc, 'username') else 'N/A',
                    'exe': proc.exe() if hasattr(proc, 'exe') else 'N/A',
                    'cmdline': ' '.join(proc.cmdline()) if proc.cmdline() else 'N/A',
                    'num_threads': proc.num_threads(),
                }

            return {
                'status': 'ok',
                'detail': detail
            }

        except psutil.NoSuchProcess:
            return {'status': 'error', 'message': f'进程 {pid} 不存在'}
        except psutil.AccessDenied:
            return {'status': 'error', 'message': f'没有权限访问进程 {pid}'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

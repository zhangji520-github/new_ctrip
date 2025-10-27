# 1. 导入 Path 用于处理文件路径
from pathlib import Path
# 2. 获取项目根目录的绝对路径
# __file__ 是当前文件的路径
# .resolve() 获取绝对路径
# .parent.parent 向上两级（tools/ → 项目根目录）
basic_dir = Path(__file__).resolve().parent.parent
# 3. 拼接数据库文件的完整路径
db = f"{basic_dir}/travel_new.sqlite"  # 这是数据库文件名

# 这个数据库才是，项目测试过程中使用的
local_file = f"{basic_dir}/travel_new.sqlite"

# 创建一个备份文件，允许我们在测试的时候可以重新开始
backup_file = f"{basic_dir}/travel2.sqlite"

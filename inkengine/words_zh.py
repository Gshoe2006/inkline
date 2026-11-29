"""Simplified Chinese words, written in Chinese (not translated from English), for the patterns that print words: the
word search's themes and sight words, the crossword's words and clues (each with its pinyin, shown to the youngest),
the logic puzzle's names and things, sayings for the cryptogram, draw-what-you-read sentences, picture words, the
sound sort's pinyin, words of the day and fill-in-the-blanks sentences. Each pattern's table takes its "zh" entry from
here (kept apart so that languages added beside it don't touch the same lines). All of it needs a native speaker's
review (packaging/translations/review.json).

Puzzles put one hanzi in a square, as Chinese crosswords (填字游戏) and word searches do, so the words are short
(two to four characters) and share characters, so that they cross.
"""

# word search: two to four hanzi a word; sight words are the first words children read and write
THEMES = {
    "animals": "小猫 小狗 老虎 狮子 大象 熊猫 猴子 兔子 斑马 长颈鹿 老鼠 绵羊 山羊 鸭子 青蛙 猫头鹰 老鹰 骆驼 河马 "
               "蝴蝶 乌龟 狐狸 松鼠 袋鼠 企鹅 孔雀 海豚 公鸡",
    "ocean": "大海 海浪 贝壳 螃蟹 鲸鱼 鲨鱼 珊瑚 章鱼 海豚 海豹 海星 水母 龙虾 海龟 沙滩 小船 珍珠 海鸥 海草 海马 "
             "灯塔 潜水艇 海岛 鱼群",
    "space": "太阳 月亮 星星 地球 火星 金星 木星 土星 水星 火箭 宇宙 银河 彗星 流星 卫星 飞船 宇航员 望远镜 星座 "
             "月球 太空 外星人 陨石 黑洞",
    "food": "苹果 香蕉 米饭 面条 饺子 包子 馒头 鸡蛋 牛奶 面包 西瓜 葡萄 橘子 草莓 豆腐 青菜 萝卜 土豆 番茄 汤圆 "
            "月饼 粽子 蛋糕 饼干 玉米 花生",
    "weather": "下雨 下雪 刮风 白云 乌云 晴天 阴天 雷声 闪电 彩虹 雾气 冰雹 霜冻 小雨 大雪 台风 暴雨 微风 雨伞 雨衣 "
               "温度 天气",
    "sports": "足球 篮球 排球 乒乓球 羽毛球 网球 游泳 跑步 跳绳 滑冰 滑雪 体操 武术 跳远 跳高 拔河 踢毽子 骑车 "
              "爬山 赛跑 太极拳 棒球",
    "autumn": "秋天 落叶 枫叶 稻谷 丰收 柿子 石榴 菊花 桂花 南瓜 玉米 大雁 松鼠 秋风 秋雨 中秋 月饼 栗子 高粱 果园 "
              "梨子 稻草人",
    "halloween": "南瓜 灯笼 鬼脸 面具 糖果 巫婆 扫帚 黑猫 蝙蝠 蜘蛛 蛛网 月亮 城堡 骷髅 魔法 帽子 夜晚 幽灵 猫头鹰 "
                 "怪物 斗篷 南瓜灯",
    "winter": "冬天 雪花 雪人 冰块 手套 围巾 帽子 棉衣 滑雪 雪橇 冰灯 春节 饺子 腊梅 寒冷 北风 冰柱 火炉 企鹅 "
              "打雪仗 堆雪人 过年 鞭炮 红包",
    "spring": "春天 桃花 柳树 小草 燕子 蝴蝶 蜜蜂 种子 发芽 花朵 春雨 春风 风筝 小鸟 蝌蚪 青蛙 竹笋 植树 迎春花 "
              "清明 杏花 嫩芽",
    "summer": "夏天 太阳 大海 沙滩 西瓜 冰棍 游泳 扇子 荷花 知了 蜻蜓 萤火虫 暑假 草帽 凉鞋 雷雨 西红柿 荷叶 冰淇淋 "
              "空调 竹席 端午",
    # first words: made of the simplest characters children write first (一年级上册)
    "sight1": "大人 小手 上山 下雨 日月 天空 山水 火车 木马 白云 小鸟 牛羊 田地 耳朵 头发 早上 中午 门口 云朵 "
              "土地 东西 今天 小草 水田 木头 大门",
    "sight2": "爸爸 妈妈 爷爷 奶奶 哥哥 姐姐 弟弟 妹妹 老师 同学 学校 朋友 书包 铅笔 桌子 椅子 窗户 汽车 公园 名字 "
              "明天 昨天 晚上 家人 小狗 小猫",
    "sight3": "谢谢 你好 再见 对不起 没关系 早上好 晚安 请问 欢迎 高兴 快乐 喜欢 认真 美丽 漂亮 聪明 勇敢 帮助 一起 "
              "每天 有趣 开心 加油 努力 礼貌",
}

# crossword: "word: clue | pinyin"; words share characters so they cross (熊猫, 小猫, 猫头鹰...)
CROSSWORD = {
    "animals": "熊猫: 黑白相间，最爱吃竹子 | xióng māo; 小猫: 喵喵叫，爱抓老鼠 | xiǎo māo; 猫头鹰: 晚上咕咕叫的鸟 | "
               "māo tóu yīng; 老鹰: 在天上飞得很高的大鸟 | lǎo yīng; 老虎: 森林之王，身上有花纹 | lǎo hǔ; 老鼠: 吱吱叫，"
               "最怕猫 | lǎo shǔ; 松鼠: 尾巴大大的，爱吃松果 | sōng shǔ; 袋鼠: 妈妈有个口袋，跳得很远 | dài shǔ; 大象: "
               "鼻子长长，耳朵像扇子 | dà xiàng; 河马: 住在河里的大动物，嘴巴很大 | hé mǎ; 斑马: 身上有黑白条纹的马 | "
               "bān mǎ; 海马: 住在海里，样子像一匹小马 | hǎi mǎ; 海豚: 聪明，会跳出水面 | hǎi tún; 海龟: 在大海里游泳的龟 "
               "| hǎi guī; 乌龟: 背着硬壳，走得很慢 | wū guī; 小狗: 汪汪叫，是人的好朋友 | xiǎo gǒu; 狗熊: 黑色的熊，"
               "爱吃蜂蜜 | gǒu xióng; 小鸡: 叽叽叫，跟着鸡妈妈 | xiǎo jī; 公鸡: 早上喔喔叫 | gōng jī; 山羊: 有胡子，"
               "会爬山 | shān yáng; 绵羊: 身上的毛可以做毛衣 | mián yáng; 猴子: 爱爬树，爱吃香蕉 | hóu zi; 兔子: 耳朵长"
               "长，爱吃萝卜 | tù zi; 狮子: 头上有长毛的大猫 | shī zi; 鸭子: 嘎嘎叫，会游泳 | yā zi; 金鱼: 在鱼缸里游来"
               "游去 | jīn yú; 长颈鹿: 脖子最长的动物 | cháng jǐng lù",
    "food": "苹果: 红红的水果 | píng guǒ; 果汁: 用水果做的饮料 | guǒ zhī; 牛奶: 白色的，奶牛给我们的 | niú nǎi; 奶糖: "
            "甜甜的，用奶做的糖 | nǎi táng; 面包: 早饭常吃，用面粉烤的 | miàn bāo; 包子: 有馅儿，蒸着吃 | bāo zi; "
            "饺子: 过年包，像小元宝 | jiǎo zi; 面条: 长长的，用筷子吃 | miàn tiáo; 米饭: 白白的，一粒一粒 | mǐ fàn; "
            "鸡蛋: 母鸡生的 | jī dàn; 蛋糕: 过生日吃，上面插蜡烛 | dàn gāo; 月饼: 中秋节吃的圆饼 | yuè bǐng; 饼干: "
            "脆脆的小点心 | bǐng gān; 西瓜: 夏天吃，外面绿里面红 | xī guā; 南瓜: 黄色的大瓜 | nán guā; 黄瓜: 绿色的，"
            "长长的 | huáng guā; 豆腐: 白白软软，用黄豆做的 | dòu fu; 土豆: 长在土里，可以做薯条 | tǔ dòu; 萝卜: "
            "小兔子最爱吃 | luó bo; 汤圆: 元宵节吃的圆团子 | tāng yuán; 草莓: 红红的，身上有小点点 | cǎo méi; 葡萄: "
            "一串一串的，紫色的 | pú tao; 香蕉: 弯弯的，黄色的 | xiāng jiāo; 糖果: 甜甜的，小朋友爱吃 | táng guǒ",
    "space": "太阳: 白天挂在天上，又大又亮 | tài yáng; 太空: 地球外面的地方 | tài kōng; 月亮: 晚上挂在天上，有时圆有时"
             "弯 | yuè liang; 月球: 绕着地球转的星球 | yuè qiú; 地球: 我们住的星球 | dì qiú; 星星: 夜空里一闪一闪 | "
             "xīng xing; 星空: 满是星星的夜空 | xīng kōng; 火星: 红色的行星 | huǒ xīng; 火箭: 飞向太空 | huǒ jiàn; "
             "金星: 天亮前最亮的行星 | jīn xīng; 木星: 最大的行星 | mù xīng; 土星: 有美丽光环的行星 | tǔ xīng; 水星: "
             "离太阳最近的行星 | shuǐ xīng; 卫星: 绕着行星转 | wèi xīng; 流星: 划过夜空的亮光 | liú xīng; 行星: 地球就"
             "是一颗 | xíng xīng; 银河: 夜空里白白的一条星河 | yín hé; 宇宙: 所有星星都在里面 | yǔ zhòu; 宇航员: 坐火箭"
             "去太空的人 | yǔ háng yuán; 飞船: 载人去太空的船 | fēi chuán; 星座: 几颗星星连成的图形 | xīng zuò; 望远镜: "
             "用来看远处的星星 | wàng yuǎn jìng",
    "ocean": "大海: 很大很大的水，水是咸的 | dà hǎi; 海浪: 一层一层拍到沙滩上 | hǎi làng; 海星: 样子像星星 | hǎi xīng; "
             "海龟: 在海里游泳的龟 | hǎi guī; 海豚: 聪明，会跳出水面 | hǎi tún; 海豹: 会拍手，爱晒太阳 | hǎi bào; "
             "海鸥: 在海边飞的白鸟 | hǎi ōu; 海岛: 海中间的一块陆地 | hǎi dǎo; 海草: 长在海里的草 | hǎi cǎo; 海马: 样"
             "子像小马的鱼 | hǎi mǎ; 河马: 住在河里，不住在海里 | hé mǎ; 鲸鱼: 海里最大的动物 | jīng yú; 鲨鱼: 牙齿尖尖"
             "的大鱼 | shā yú; 金鱼: 住在鱼缸里 | jīn yú; 章鱼: 有八条腿 | zhāng yú; 水母: 软软的，会蜇人 | shuǐ mǔ; "
             "螃蟹: 横着走路，有两只大钳子 | páng xiè; 贝壳: 在沙滩上捡到 | bèi ké; 沙滩: 可以堆沙堡 | shā tān; 珍珠: "
             "贝壳里亮晶晶的珠子 | zhēn zhū; 珊瑚: 海底五颜六色的 | shān hú; 小船: 在水上漂 | xiǎo chuán; 帆船: 靠风"
             "吹着走的船 | fān chuán; 灯塔: 晚上给船照路 | dēng tǎ",
    "weather": "下雨: 天上掉水滴 | xià yǔ; 雨伞: 下雨时撑开 | yǔ sǎn; 雨衣: 下雨时穿上 | yǔ yī; 小雨: 毛毛的雨 | xiǎo "
               "yǔ; 下雪: 天上飘雪花 | xià xuě; 雪花: 白白的，六个角 | xuě huā; 雪人: 用雪堆起来的人 | xuě rén; 大雪: "
               "很多很多的雪 | dà xuě; 白云: 天上白白的，像棉花 | bái yún; 乌云: 黑黑的，快下雨了 | wū yún; 云朵: 一朵"
               "一朵的云 | yún duǒ; 晴天: 有太阳的好天气 | qíng tiān; 天气: 晴天、雨天都是 | tiān qì; 阴天: 看不见太阳 | "
               "yīn tiān; 雷声: 轰隆隆的响声 | léi shēng; 雷雨: 打雷又下雨 | léi yǔ; 闪电: 天上一道亮光 | shǎn diàn; "
               "彩虹: 雨后天上七种颜色 | cǎi hóng; 大风: 吹得树摇来摇去 | dà fēng; 微风: 轻轻的风 | wēi fēng; 台风: 很大"
               "很大的风和雨 | tái fēng; 冰雹: 天上掉下的小冰球 | bīng báo; 冰块: 冻起来的水 | bīng kuài",
    "sports": "足球: 用脚踢进球门 | zú qiú; 篮球: 投进高高的篮筐 | lán qiú; 排球: 隔着网用手打 | pái qiú; 网球: 用球拍"
              "打，隔着网 | wǎng qiú; 球拍: 打网球要用它 | qiú pāi; 棒球: 用球棒打 | bàng qiú; 乒乓球: 在桌子上打的"
              "小白球 | pīng pāng qiú; 羽毛球: 用羽毛做的球 | yǔ máo qiú; 游泳: 在水里游 | yóu yǒng; 跑步: 用脚跑 | "
              "pǎo bù; 赛跑: 比谁跑得快 | sài pǎo; 跳绳: 绳子一甩就跳 | tiào shéng; 跳远: 比谁跳得远 | tiào yuǎn; "
              "跳高: 比谁跳得高 | tiào gāo; 滑冰: 在冰上滑 | huá bīng; 滑雪: 在雪山上滑 | huá xuě; 体操: 在垫子上翻跟"
              "头 | tǐ cāo; 拔河: 两队拉一根绳子 | bá hé; 爬山: 一步一步上山 | pá shān; 骑车: 骑自行车 | qí chē; "
              "金牌: 第一名得到的奖牌 | jīn pái; 球队: 一起打球的人 | qiú duì",
    "autumn": "秋天: 树叶变黄的季节 | qiū tiān; 秋风: 秋天吹的风 | qiū fēng; 秋雨: 秋天下的雨 | qiū yǔ; 中秋: 吃月饼、"
              "看月亮的节日 | zhōng qiū; 落叶: 从树上掉下来的叶子 | luò yè; 枫叶: 秋天变红的叶子 | fēng yè; 树叶: 长"
              "在树上，绿了又黄 | shù yè; 果树: 结果子的树 | guǒ shù; 果园: 种了很多果树的地方 | guǒ yuán; 苹果: 秋天"
              "成熟的红果子 | píng guǒ; 柿子: 橙色的，很甜 | shì zi; 栗子: 外面有刺，炒着吃 | lì zi; 石榴: 里面有很多"
              "红籽 | shí liu; 南瓜: 又大又圆的黄色瓜 | nán guā; 菊花: 秋天开的花 | jú huā; 桂花: 很香的小黄花 | guì huā; "
              "稻谷: 秋天收的粮食 | dào gǔ; 稻草人: 站在田里吓小鸟 | dào cǎo rén; 丰收: 收了很多粮食 | fēng shōu; "
              "大雁: 秋天往南飞的鸟 | dà yàn; 松鼠: 秋天忙着藏松果 | sōng shǔ; 月饼: 中秋节吃的 | yuè bǐng",
    "halloween": "南瓜: 挖空了可以做灯 | nán guā; 南瓜灯: 南瓜做的灯 | nán guā dēng; 灯笼: 里面点着灯 | dēng long; "
                 "面具: 戴在脸上 | miàn jù; 鬼脸: 做出来吓人的脸 | guǐ liǎn; 糖果: 小朋友去要的 | táng guǒ; 巫婆: 骑"
                 "扫帚的老婆婆 | wū pó; 扫帚: 巫婆骑着它飞 | sào zhou; 黑猫: 黑色的猫 | hēi māo; 黑夜: 天黑的时候 | "
                 "hēi yè; 夜晚: 天黑以后 | yè wǎn; 蝙蝠: 晚上飞的动物 | biān fú; 蜘蛛: 会织网，有八条腿 | zhī zhū; 蛛网: "
                 "蜘蛛织的网 | zhū wǎng; 魔法: 巫婆会用的本领 | mó fǎ; 魔术: 变来变去的把戏 | mó shù; 城堡: 有高塔的大"
                 "房子 | chéng bǎo; 骷髅: 只有骨头的样子 | kū lóu; 幽灵: 白白的，飘来飘去 | yōu líng; 帽子: 巫婆戴的尖尖"
                 "的东西 | mào zi; 斗篷: 披在身上的长衣服 | dǒu peng; 猫头鹰: 晚上咕咕叫的鸟 | māo tóu yīng",
    "winter": "冬天: 最冷的季节 | dōng tiān; 冬瓜: 绿色的大瓜，冬天也有 | dōng guā; 雪花: 冬天从天上飘下来 | xuě huā; "
              "雪人: 用雪堆的人 | xuě rén; 堆雪人: 冬天在雪地里玩 | duī xuě rén; 打雪仗: 拿雪球扔来扔去 | dǎ xuě zhàng; "
              "雪橇: 在雪上滑的车 | xuě qiāo; 滑雪: 在雪山上滑 | huá xuě; 手套: 戴在手上保暖 | shǒu tào; 围巾: 围在脖"
              "子上 | wéi jīn; 帽子: 戴在头上 | mào zi; 棉衣: 厚厚的暖和衣服 | mián yī; 冰块: 水冻成的 | bīng kuài; "
              "冰灯: 用冰做的灯 | bīng dēng; 冰柱: 屋檐下挂着的冰 | bīng zhù; 春节: 中国人最大的节日 | chūn jié; 过年: "
              "放鞭炮、拿红包 | guò nián; 红包: 过年长辈给的 | hóng bāo; 鞭炮: 过年放，噼里啪啦 | biān pào; 饺子: 过年"
              "包，像元宝 | jiǎo zi; 北风: 冬天从北边吹来的风 | běi fēng; 火炉: 冬天烤火取暖 | huǒ lú; 企鹅: 住在冰天"
              "雪地里的鸟 | qǐ é; 腊梅: 冬天开的花 | là méi",
    "spring": "春天: 花开的季节 | chūn tiān; 春风: 春天暖暖的风 | chūn fēng; 春雨: 春天细细的雨 | chūn yǔ; 桃花: 粉红色"
              "的花 | táo huā; 花朵: 一朵一朵的花 | huā duǒ; 杏花: 春天开，白里带红 | xìng huā; 迎春花: 早春开的小黄花 | "
              "yíng chūn huā; 柳树: 细细的枝条垂下来 | liǔ shù; 植树: 春天种树 | zhí shù; 小草: 春天从地里钻出来 | xiǎo "
              "cǎo; 小鸟: 在树上唱歌 | xiǎo niǎo; 燕子: 春天飞回来的鸟 | yàn zi; 蝴蝶: 翅膀很美丽 | hú dié; 蜜蜂: 采"
              "花蜜 | mì fēng; 蜂蜜: 蜜蜂做的，甜甜的 | fēng mì; 种子: 种在土里会发芽 | zhǒng zi; 发芽: 种子长出小芽 | "
              "fā yá; 嫩芽: 刚长出来的芽 | nèn yá; 风筝: 春天在天上飞 | fēng zheng; 蝌蚪: 青蛙小的时候 | kē dǒu; 青蛙: "
              "呱呱叫，会捉虫 | qīng wā; 竹笋: 竹子小的时候 | zhú sǔn; 清明: 春天的一个节日 | qīng míng",
    "summer": "夏天: 最热的季节 | xià tiān; 太阳: 夏天晒得很热 | tài yáng; 大海: 夏天去玩水 | dà hǎi; 海边: 大海旁边 | "
              "hǎi biān; 沙滩: 海边软软的沙子 | shā tān; 西瓜: 夏天吃，又大又甜 | xī guā; 西红柿: 红红的，又叫番茄 | xī "
              "hóng shì; 冰棍: 冰冰凉凉，吃了解热 | bīng gùn; 冰淇淋: 甜甜的冷饮 | bīng qí lín; 游泳: 夏天在水里玩 | yóu "
              "yǒng; 扇子: 扇一扇就凉快 | shàn zi; 荷花: 开在池塘里的花 | hé huā; 荷叶: 圆圆的大叶子 | hé yè; 知了: 夏"
              "天在树上叫 | zhī liǎo; 蜻蜓: 有四个翅膀，会点水 | qīng tíng; 萤火虫: 晚上会发光的虫 | yíng huǒ chóng; "
              "暑假: 夏天的长假 | shǔ jià; 草帽: 夏天戴着遮太阳 | cǎo mào; 凉鞋: 夏天穿的鞋 | liáng xié; 雷雨: 夏天常有，"
              "打雷又下雨 | léi yǔ; 端午: 吃粽子、划龙舟的节日 | duān wǔ; 粽子: 端午节吃的 | zòng zi",
}

# crossword words that link the others (sharing characters), so more of them cross; added to each theme
LINKS = {
    "animals": "小马: 马的孩子 | xiǎo mǎ; 小羊: 羊的孩子 | xiǎo yáng; 海狮: 住在海里，会顶球 | hǎi shī; 白兔: 白白的兔子 | bái tù; "
        "小白兔: 白白的小兔子，蹦蹦跳跳 | xiǎo bái tù; 熊猫宝宝: 熊猫的孩子 | xióng māo bǎo bao; 大熊猫: 中国的国宝 | dà xióng māo; "
        "鸭蛋: 鸭子生的蛋 | yā dàn; 鸡蛋: 母鸡生的蛋 | jī dàn; 老虎: 森林之王 | lǎo hǔ",
    "food": "牛肉: 牛身上的肉 | niú ròu; 鸡肉: 鸡身上的肉 | jī ròu; 肉包: 有肉馅的包子 | ròu bāo; 豆浆: 黄豆磨成的饮料 | dòu jiāng; "
        "豆奶: 用豆子做的奶 | dòu nǎi; 瓜子: 嗑着吃的小籽 | guā zǐ; 汤面: 有汤的面条 | tāng miàn; 饭团: 捏成团的米饭 | fàn tuán; "
        "果冻: 软软的、会晃的甜点 | guǒ dòng; 面饼: 用面做的饼 | miàn bǐng; 西红柿: 红红的，又叫番茄 | xī hóng shì; 红糖: 红色的糖 | hóng táng",
    "space": "太阳系: 太阳和它的行星 | tài yáng xì; 月光: 月亮的光 | yuè guāng; 星光: 星星的光 | xīng guāng; 阳光: 太阳的光 | yáng guāng; "
        "火光: 火的光 | huǒ guāng; 地球仪: 小小的地球模型 | dì qiú yí; 飞机: 在天上飞，不能去太空 | fēi jī; "
        "宇宙飞船: 带人去太空 | yǔ zhòu fēi chuán; 星球: 太空里的大球 | xīng qiú; 卫星: 绕着行星转 | wèi xīng; "
        "外星人: 从别的星球来的 | wài xīng rén",
    "ocean": "海水: 咸咸的水 | hǎi shuǐ; 潜水: 到水下面去 | qián shuǐ; 水草: 长在水里的草 | shuǐ cǎo; 海底: 大海的最下面 | hǎi dǐ; "
        "小鱼: 小小的鱼 | xiǎo yú; 鱼船: 打鱼的船 | yú chuán; 船长: 开船的人 | chuán zhǎng; 沙子: 沙滩上的小颗粒 | shā zi; "
        "海浪花: 海浪打出的白花 | hǎi làng huā; 浪花: 浪溅起的水花 | làng huā; 鱼群: 很多鱼游在一起 | yú qún; 海边: 大海旁边 | hǎi biān",
    "weather": "雨点: 一滴一滴的雨 | yǔ diǎn; 风雨: 风和雨 | fēng yǔ; 风雪: 风和雪 | fēng xuě; 大雨: 很大的雨 | dà yǔ",
    "sports": "球场: 打球的地方 | qiú chǎng; 足球场: 踢足球的地方 | zú qiú chǎng; 跳水: 从高台跳进水里 | tiào shuǐ; 水球: 在水里打的球 | shuǐ qiú; "
        "冰球: 在冰上打的球 | bīng qiú; 雪球: 雪捏成的球 | xuě qiú; 长跑: 跑很远的路 | cháng pǎo; 跑道: 跑步的路 | pǎo dào; "
        "高山: 很高的山 | gāo shān; 山顶: 山的最高处 | shān dǐng; 球衣: 打球时穿的衣服 | qiú yī; 金牌: 第一名的奖牌 | jīn pái",
    "autumn": "秋叶: 秋天的叶子 | qiū yè; 叶子: 长在树枝上 | yè zi; 果子: 树上结的 | guǒ zi; 果实: 植物结的果 | guǒ shí; 红叶: 红色的叶子 | hóng yè; "
        "黄叶: 黄色的叶子 | huáng yè; 稻田: 种稻子的田 | dào tián; 田野: 一大片田地 | tián yě; 中秋节: 八月十五 | zhōng qiū jié; "
        "秋收: 秋天收庄稼 | qiū shōu; 月亮: 中秋节的月亮最圆 | yuè liang",
    "halloween": "黑猫: 黑色的猫 | hēi māo; 猫头鹰: 晚上咕咕叫 | māo tóu yīng; 夜空: 晚上的天空 | yè kōng; 月夜: 有月亮的夜晚 | yuè yè; "
        "灯光: 灯的光 | dēng guāng; 糖人: 用糖做的小人 | táng rén; 鬼怪: 故事里吓人的东西 | guǐ guài; 怪兽: 奇怪的大野兽 | guài shòu; "
        "魔法帽: 巫婆戴的尖帽子 | mó fǎ mào; 黑色: 像夜晚一样的颜色 | hēi sè; 南瓜子: 南瓜里的籽 | nán guā zǐ",
    "winter": "雪地: 盖满雪的地 | xuě dì; 冰雪: 冰和雪 | bīng xuě; 冰山: 冰做的山 | bīng shān; 雪山: 盖满雪的山 | xuě shān; "
        "冬衣: 冬天穿的衣服 | dōng yī; 棉帽: 棉做的帽子 | mián mào; 手指: 手上有五个 | shǒu zhǐ; 年夜饭: 除夕全家吃的饭 | nián yè fàn; "
        "新年: 一年的开始 | xīn nián; 红灯笼: 过年挂的红灯 | hóng dēng long",
    "spring": "春花: 春天的花 | chūn huā; 花草: 花和草 | huā cǎo; 草地: 长满草的地 | cǎo dì; 小草: 绿绿的 | xiǎo cǎo; 柳叶: 柳树的叶子 | liǔ yè; "
        "树叶: 树上的叶子 | shù yè; 种树: 把树种下 | zhòng shù; 蜜蜂: 采蜜 | mì fēng; 花蜜: 花里甜甜的汁 | huā mì; "
        "青草: 绿色的草 | qīng cǎo; 春耕: 春天耕地 | chūn gēng",
    "summer": "夏日: 夏天的日子 | xià rì; 日光: 太阳的光 | rì guāng; 海水: 咸咸的 | hǎi shuǐ; 水果: 西瓜就是一种 | shuǐ guǒ; "
        "冰水: 冰凉的水 | bīng shuǐ; 冰块: 放进饮料里 | bīng kuài; 荷塘: 长荷花的池塘 | hé táng; 草地: 长满草的地 | cǎo dì; "
        "西瓜汁: 西瓜榨的汁 | xī guā zhī; 游泳池: 游泳的水池 | yóu yǒng chí; 水池: 装水的池子 | shuǐ chí",
}
for _theme, _more in LINKS.items():
    CROSSWORD[_theme] += "; " + _more

# logic puzzle: names, then the things (the word in the grid, the words in a clue); clue templates in zh.json
LOGIC = {
    "child": "小明 小红 小华 小丽 小军 小芳 小强 小雨 小林 小月",
    "pet": [("小狗", "小狗"), ("小猫", "小猫"), ("兔子", "兔子"), ("金鱼", "金鱼"), ("鹦鹉", "鹦鹉"), ("仓鼠", "仓鼠"),
            ("乌龟", "乌龟")],
    "colour": [("红", "红"), ("蓝", "蓝"), ("绿", "绿"), ("黄", "黄"), ("紫", "紫"), ("橙", "橙")],
    "fruit": [("苹果", "苹果"), ("香蕉", "香蕉"), ("梨", "梨"), ("橘子", "橘子"), ("葡萄", "葡萄"), ("樱桃", "樱桃"),
              ("桃子", "桃子")],
    "sport": [("足球", "足球"), ("篮球", "篮球"), ("乒乓球", "乒乓球"), ("羽毛球", "羽毛球"), ("网球", "网球"),
              ("排球", "排球")],
}

# cryptogram: old sayings (成语 and 俗语) and Inkline's own; a space after a comma lets a long one break there
SAYINGS = ["友善待人。", "梦想要大。", "永不放弃。", "熟能生巧。", "一寸光阴一寸金。", "笑一笑，十年少。",
           "读书破万卷。", "每天都是新的开始。", "众人拾柴火焰高。", "失败是成功之母。", "有志者，事竟成。",
           "早起的鸟儿有虫吃。", "滴水穿石。", "书是通向新世界的门。", "三人行，必有我师。", "善良是大家都懂的语言。"]

# draw what you read: level 1 for ages 4-6 (short and simple), 2 for 7-9, 3 for 10 and up
READ_SENTENCES = [
    ["一个大红球。", "垫子上有一只猫。", "太阳很热。", "鱼缸里有一条鱼。", "两个绿苹果。", "戴帽子的小狗。",
     "海上有一条船。", "三颗黄星星。", "树上有一只鸟。", "一辆小蓝车。", "池塘里有一只鸭子。", "插着蜡烛的蛋糕。"],
    ["大树下面有一个红球。", "一个女孩在有风的山坡上放风筝。", "两只猫在软软的蓝沙发上睡觉。",
     "雪人戴着帽子，围着长长的围巾。", "火箭从月亮和星星旁边飞过。", "一只青蛙坐在池塘中间的叶子上。",
     "窗边的花盆里有四朵花。", "一个男孩在沙滩上吃冰淇淋。", "蜘蛛在两根树枝中间织了一张网。",
     "高高的长颈鹿在吃树上的叶子。", "一只小老鼠躲在一大块奶酪后面。", "火车开过河上的桥。"],
    ["灯塔立在风浪很大的海中的岩石上。一条挂着一张帆的小船正向它开去。",
     "城堡有两座塔，塔顶插着旗子。一条龙睡在大门前。",
     "下雨天，一辆公共汽车停在车站。三个打着伞的人在排队。",
     "一棵老橡树上搭着一座树屋。一架绳梯垂下来，一只猫正往上爬。",
     "一位宇航员飘在空间站外面。她身后是地球。",
     "水果摊上的篮子里放着水果。左边是香蕉，右边是葡萄。",
     "一个有条纹的热气球飘在农场上空。下面，几头牛站在红色的谷仓旁边。",
     "海盗船有三根桅杆和一面旗子。一只鹦鹉站在船长的肩膀上。",
     "一只蜗牛和一只瓢虫在花园的墙上赛跑。蜗牛跑在前面。",
     "机器人在温室里给植物浇水。有一棵植物比机器人还高。",
     "两个孩子在堆一座有护城河的沙堡。一个大浪就要冲过来了。",
     "面包店的橱窗里有三个蛋糕。最大的蛋糕上有一颗樱桃。"],
]

# memory cards: the pictures' names
PICTURES = {"house": "房子", "star": "星星", "heart": "爱心", "fish": "鱼", "boat": "船", "rocket": "火箭", "tree": "树",
            "cat": "猫", "crown": "王冠", "kite": "风筝", "cup": "杯子", "car": "汽车", "umbrella": "雨伞",
            "apple": "苹果", "gem": "宝石", "butterfly": "蝴蝶"}

# sound sort: what children learn first in Chinese is pinyin, so the words are sorted by the initial (声母) of their
# first syllable: b p m f d t n l, then g k h j q x, then zh ch sh z c s. Each word with its pinyin, so a child who
# doesn't read the characters yet can sort it by sound
SOUNDS = [
    ("start", {"b": ["爸爸 bàba", "白菜 báicài", "包子 bāozi", "杯子 bēizi", "鼻子 bízi", "冰棍 bīnggùn",
                     "板凳 bǎndèng", "本子 běnzi"],
               "p": ["苹果 píngguǒ", "葡萄 pútao", "螃蟹 pángxiè", "盘子 pánzi", "皮球 píqiú", "跑步 pǎobù",
                     "朋友 péngyou", "瀑布 pùbù"],
               "m": ["妈妈 māma", "猫咪 māomī", "帽子 màozi", "米饭 mǐfàn", "蜜蜂 mìfēng", "馒头 mántou",
                     "毛巾 máojīn", "木马 mùmǎ"],
               "f": ["飞机 fēijī", "房子 fángzi", "风筝 fēngzheng", "蜂蜜 fēngmì", "番茄 fānqié", "饭碗 fànwǎn",
                     "肥皂 féizào", "斧头 fǔtou"],
               "d": ["大象 dàxiàng", "弟弟 dìdi", "灯笼 dēnglong", "豆子 dòuzi", "蛋糕 dàngāo", "肚子 dùzi",
                     "电视 diànshì", "地图 dìtú"],
               "t": ["兔子 tùzi", "太阳 tàiyáng", "糖果 tángguǒ", "桃子 táozi", "土豆 tǔdòu", "头发 tóufa",
                     "梯子 tīzi", "铁路 tiělù"],
               "n": ["奶奶 nǎinai", "牛奶 niúnǎi", "南瓜 nánguā", "鸟窝 niǎowō", "柠檬 níngméng", "女孩 nǚhái",
                     "闹钟 nàozhōng", "泥土 nítǔ"],
               "l": ["老虎 lǎohǔ", "篮球 lánqiú", "萝卜 luóbo", "辣椒 làjiāo", "铃铛 língdang", "楼梯 lóutī",
                     "绿叶 lǜyè", "轮子 lúnzi"]}),
    ("start", {"g": ["哥哥 gēge", "狗熊 gǒuxióng", "鸽子 gēzi", "公鸡 gōngjī", "果汁 guǒzhī", "锅盖 guōgài",
                     "鼓手 gǔshǒu", "瓜子 guāzǐ"],
               "k": ["筷子 kuàizi", "裤子 kùzi", "孔雀 kǒngquè", "口袋 kǒudai", "蝌蚪 kēdǒu", "可乐 kělè",
                     "宽大 kuāndà", "课本 kèběn"],
               "h": ["猴子 hóuzi", "花朵 huāduǒ", "蝴蝶 húdié", "河马 hémǎ", "火车 huǒchē", "荷花 héhuā",
                     "黄瓜 huángguā", "海豚 hǎitún"],
               "j": ["鸡蛋 jīdàn", "姐姐 jiějie", "饺子 jiǎozi", "金鱼 jīnyú", "橘子 júzi", "剪刀 jiǎndāo",
                     "镜子 jìngzi", "积木 jīmù"],
               "q": ["气球 qìqiú", "青蛙 qīngwā", "企鹅 qǐ'é", "铅笔 qiānbǐ", "裙子 qúnzi", "桥梁 qiáoliáng",
                     "钱包 qiánbāo", "蜻蜓 qīngtíng"],
               "x": ["西瓜 xīguā", "熊猫 xióngmāo", "小鸟 xiǎoniǎo", "星星 xīngxing", "鞋子 xiézi", "香蕉 xiāngjiāo",
                     "雪人 xuěrén", "信封 xìnfēng"]}),
    ("start", {"zh": ["猪 zhū", "桌子 zhuōzi", "竹子 zhúzi", "蜘蛛 zhīzhū", "纸船 zhǐchuán", "珍珠 zhēnzhū",
                      "钟表 zhōngbiǎo", "章鱼 zhāngyú"],
               "ch": ["虫子 chóngzi", "窗户 chuānghu", "船长 chuánzhǎng", "叉子 chāzi", "茶杯 chábēi", "床单 chuángdān",
                      "春天 chūntiān", "尺子 chǐzi"],
               "sh": ["狮子 shīzi", "书包 shūbāo", "手套 shǒutào", "沙子 shāzi", "勺子 sháozi", "山羊 shānyáng",
                      "树叶 shùyè", "石头 shítou"],
               "z": ["嘴巴 zuǐba", "粽子 zòngzi", "足球 zúqiú", "字典 zìdiǎn", "座位 zuòwèi", "早饭 zǎofàn",
                     "紫色 zǐsè", "枣树 zǎoshù"],
               "c": ["草莓 cǎoméi", "彩虹 cǎihóng", "刺猬 cìwei", "菜园 càiyuán", "厕所 cèsuǒ", "葱花 cōnghuā",
                     "醋瓶 cùpíng", "村庄 cūnzhuāng"],
               "s": ["松鼠 sōngshǔ", "伞 sǎn", "扫帚 sàozhou", "三角 sānjiǎo", "森林 sēnlín", "塑料 sùliào",
                     "蒜头 suàntóu", "嗓子 sǎngzi"]}),
]

# words of the day: things to draw (ages 4-6), describing and doing words (7-9), richer words (10 and up)
WORDS_OF_THE_DAY = [["苹果", "彩虹", "火箭", "乌龟", "城堡", "铅笔", "花朵", "蜘蛛", "恐龙", "花园", "小猫", "雪人"],
                    ["巨大", "悄悄", "温柔", "好奇", "闪亮", "勇敢", "开心", "翻滚", "凶猛", "暖和", "散步", "生气"],
                    ["犹豫", "壮观", "脆弱", "说服", "古老", "坚定", "阴沉", "丰富", "谨慎", "鲜艳", "慷慨", "神秘"]]

# fill in the blanks: Inkline's sentences, the missing word in [brackets]; plain ones for words typed in
BLANKS = ["[小猫]在沙发上睡觉。", "我看见一辆红色的[公共汽车]。", "放学后我们在[公园]里玩。", "今天的[太阳]很热。",
          "我的小狗喜欢快快地[跑]。", "天气冷，她穿上了[外套]。", "一条[鱼]在池塘里游泳。", "请[帮]我搬这个箱子。",
          "小鸟在树上做了一个[窝]。", "我[喜欢]吃苹果。", "弟弟八点就去[睡觉]了。", "小宝宝今天很[高兴]。",
          "我们读了一本关于恐龙的[书]。", "你能[跳]过这个水坑吗？", "[青蛙]跳到了荷叶上。",
          "生日那天，朋友送给我一个[礼物]。", "开始[下雨]了，我们就进屋了。", "农民伯伯每天早上给奶牛[挤奶]。",
          "睡觉前我要[刷牙]。", "老城堡里又[黑]又有很多蜘蛛网。", "种子需要[水]才能长大。", "小兔子躲在了草丛[下面]。",
          "一个[星期]有七天。", "小朋友们被小丑逗得哈哈[大笑]。"]
PLAIN = ["我的词语是[{}]。", "你会写[{}]吗？", "我认识[{}]这个词。"]

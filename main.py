import asyncio
import logging
import uuid
import json
import os
import random
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardButton, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.filters import CommandStart, Command
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from questions import questions as default_questions_dict
from translations import TEXTS

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

TESTS_FILE = "user_custom_tests.json"
USERS_FILE = "users_db.json"

def load_data(file_name, default_val):
    if os.path.exists(file_name):
        with open(file_name, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except:
                return default_val
    return default_val

def save_data(file_name, data):
    with open(file_name, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

user_custom_tests = load_data(TESTS_FILE, {})
users_db = load_data(USERS_FILE, {}) 
user_data = {}

def get_text(user_id, key, *args):
    lang = users_db.get(str(user_id), {}).get("lang", "uz")
    if lang not in TEXTS:
        lang = "uz"
    text = TEXTS[lang].get(key, TEXTS["uz"].get(key, ""))
    if args:
        return text.format(*args)
    return text

def get_menu_keyboard(user_id):
    builder = ReplyKeyboardBuilder()
    builder.button(text=get_text(user_id, "btn_start_quiz"))
    builder.button(text=get_text(user_id, "btn_top"))
    builder.button(text=get_text(user_id, "btn_create"))
    builder.button(text=get_text(user_id, "btn_add_q"))
    builder.button(text=get_text(user_id, "btn_my"))
    builder.button(text=get_text(user_id, "btn_lang"))
    builder.adjust(2, 2, 2)
    return builder.as_markup(resize_keyboard=True)

def get_cancel_keyboard(user_id):
    builder = ReplyKeyboardBuilder()
    builder.button(text=get_text(user_id, "btn_cancel"))
    return builder.as_markup(resize_keyboard=True)

def is_btn(key):
    return lambda message: message.text in [TEXTS[l].get(key) for l in TEXTS]

class TestCreationForm(StatesGroup):
    waiting_for_test_name = State()

class AddQuestionForm(StatesGroup):
    waiting_for_question = State()
    waiting_for_options = State()
    waiting_for_answer = State()

@dp.message(CommandStart())
async def cmd_start(message: Message):
    user_id = str(message.from_user.id)
    if user_id not in users_db:
        users_db[user_id] = {
            "name": message.from_user.full_name,
            "total_score": 0,
            "lang": "uz"
        }
        save_data(USERS_FILE, users_db)

    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🇺🇿 O'zbek", callback_data="lang_uz"))
    builder.add(InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"))
    builder.add(InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"))
    builder.adjust(3)
    
    await message.answer(get_text(user_id, "lang_choose"), reply_markup=builder.as_markup())
    
    text = get_text(user_id, "menu")
    await message.answer(text, reply_markup=get_menu_keyboard(user_id))

@dp.message(Command("language"))
@dp.message(is_btn("btn_lang"))
async def cmd_language(message: Message):
    user_id = str(message.from_user.id)
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🇺🇿 O'zbek", callback_data="lang_uz"))
    builder.add(InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"))
    builder.add(InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"))
    builder.adjust(3)
    await message.answer(get_text(user_id, "lang_choose"), reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("lang_"))
async def process_lang_selection(callback: CallbackQuery):
    lang_code = callback.data.split('_')[1]
    user_id = str(callback.from_user.id)
    
    if user_id not in users_db:
        users_db[user_id] = {"name": callback.from_user.full_name, "total_score": 0}
        
    users_db[user_id]["lang"] = lang_code
    save_data(USERS_FILE, users_db)
    
    await callback.message.edit_text(get_text(user_id, "lang_set"))
    await bot.send_message(callback.message.chat.id, get_text(user_id, "menu"), reply_markup=get_menu_keyboard(user_id))
    await callback.answer()

@dp.message(Command("cancel"))
@dp.message(is_btn("btn_cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    await state.clear()
    await message.answer(get_text(user_id, "cancel"), reply_markup=get_menu_keyboard(user_id))

@dp.message(Command("top"))
@dp.message(is_btn("btn_top"))
async def cmd_top(message: Message):
    user_id = str(message.from_user.id)
    if not users_db:
        await message.answer(get_text(user_id, "top_empty"))
        return
    
    sorted_users = sorted(users_db.values(), key=lambda x: x.get("total_score", 0), reverse=True)
    text = get_text(user_id, "top_title")
    
    for i, u in enumerate(sorted_users[:10], 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
        text += f"{medal} {u['name']} — {u.get('total_score', 0)}\n"
    
    await message.answer(text)

@dp.message(Command("create_test"))
@dp.message(is_btn("btn_create"))
async def create_test(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    await message.answer(get_text(user_id, "create_test_prompt"), reply_markup=get_cancel_keyboard(user_id))
    await state.set_state(TestCreationForm.waiting_for_test_name)

@dp.message(TestCreationForm.waiting_for_test_name)
async def process_test_name(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    
    if message.text in [TEXTS[l].get("btn_cancel") for l in TEXTS]:
        await state.clear()
        await message.answer(get_text(user_id, "cancel"), reply_markup=get_menu_keyboard(user_id))
        return

    test_name = message.text
    test_id = str(uuid.uuid4())[:8]
    
    if user_id not in user_custom_tests:
        user_custom_tests[user_id] = {}
        
    user_custom_tests[user_id][test_id] = {
        "name": test_name,
        "questions": []
    }
    save_data(TESTS_FILE, user_custom_tests)
    
    await message.answer(get_text(user_id, "test_created", test_name), reply_markup=get_menu_keyboard(user_id))
    await state.clear()

@dp.message(Command("add_question"))
@dp.message(is_btn("btn_add_q"))
async def add_question_start(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in user_custom_tests or not user_custom_tests[user_id]:
        await message.answer(get_text(user_id, "no_test"))
        return
        
    builder = InlineKeyboardBuilder()
    for t_id, t_data in user_custom_tests[user_id].items():
        builder.add(InlineKeyboardButton(text=t_data["name"], callback_data=f"seltest_{t_id}"))
    builder.adjust(1)
    
    await message.answer(get_text(user_id, "add_q_prompt"), reply_markup=builder.as_markup())
    await bot.send_message(message.chat.id, "⬇️", reply_markup=get_cancel_keyboard(user_id))

@dp.callback_query(F.data.startswith("seltest_"))
async def process_test_selection(callback: CallbackQuery, state: FSMContext):
    test_id = callback.data.split('_')[1]
    user_id = str(callback.from_user.id)
    await state.update_data(target_test_id=test_id)
    await callback.message.edit_text(get_text(user_id, "q_text_prompt"))
    await state.set_state(AddQuestionForm.waiting_for_question)
    await callback.answer()

@dp.message(AddQuestionForm.waiting_for_question)
async def process_question(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if message.text in [TEXTS[l].get("btn_cancel") for l in TEXTS]:
        await state.clear()
        await message.answer(get_text(user_id, "cancel"), reply_markup=get_menu_keyboard(user_id))
        return

    await state.update_data(q=message.text)
    await message.answer(get_text(user_id, "q_opt_prompt"))
    await state.set_state(AddQuestionForm.waiting_for_options)

@dp.message(AddQuestionForm.waiting_for_options)
async def process_options(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if message.text in [TEXTS[l].get("btn_cancel") for l in TEXTS]:
        await state.clear()
        await message.answer(get_text(user_id, "cancel"), reply_markup=get_menu_keyboard(user_id))
        return

    options = [opt.strip() for opt in message.text.split(',') if opt.strip()]
    if len(options) < 2 or len(options) > 4:
        await message.answer(get_text(user_id, "q_opt_err"))
        return
        
    await state.update_data(options=options)
    builder = InlineKeyboardBuilder()
    for i, opt in enumerate(options):
        builder.add(InlineKeyboardButton(text=opt, callback_data=f"setans_{i}"))
    builder.adjust(1)
    
    await message.answer(get_text(user_id, "q_ans_prompt"), reply_markup=builder.as_markup())
    await state.set_state(AddQuestionForm.waiting_for_answer)

@dp.callback_query(AddQuestionForm.waiting_for_answer, F.data.startswith("setans_"))
async def process_correct_answer(callback: CallbackQuery, state: FSMContext):
    opt_index = int(callback.data.split('_')[1])
    data = await state.get_data()
    
    target_test_id = data['target_test_id']
    question_text = data['q']
    options = data['options']
    correct_ans = options[opt_index]
    
    user_id = str(callback.from_user.id)
    
    user_custom_tests[user_id][target_test_id]["questions"].append({
        "q": question_text,
        "options": options,
        "answer": correct_ans
    })
    save_data(TESTS_FILE, user_custom_tests)
    
    await callback.message.edit_text(get_text(user_id, "q_added", question_text, correct_ans))
    await bot.send_message(callback.message.chat.id, "✅", reply_markup=get_menu_keyboard(user_id))
    await callback.answer()
    await state.clear()


@dp.message(Command("my_tests"))
@dp.message(is_btn("btn_my"))
async def my_tests_list(message: Message):
    user_id = str(message.from_user.id)
    if user_id not in user_custom_tests or not user_custom_tests[user_id]:
        await message.answer(get_text(user_id, "no_test"))
        return
        
    text = get_text(user_id, "my_tests_title")
    for t_id, t_data in user_custom_tests[user_id].items():
        q_count = len(t_data["questions"])
        text += get_text(user_id, "my_tests_item", t_data['name'], q_count)
        
    await message.answer(text)

@dp.message(Command("start_quiz"))
@dp.message(is_btn("btn_start_quiz"))
async def start_quiz_cmd(message: Message):
    user_id = str(message.from_user.id)
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(text=get_text(user_id, "default_test"), callback_data="play_default"))
    
    if user_id in user_custom_tests:
        for t_id, t_data in user_custom_tests[user_id].items():
            if len(t_data["questions"]) > 0:
                builder.add(InlineKeyboardButton(text=get_text(user_id, "your_test", t_data['name']), callback_data=f"play_{user_id}_{t_id}")) 
                
    builder.adjust(1)
    await message.answer(get_text(user_id, "quiz_choose"), reply_markup=builder.as_markup())


@dp.callback_query(F.data.startswith("play_"))
async def prepare_to_play(callback: CallbackQuery):
    data_parts = callback.data.split('_', 2) 
    owner_id = "default"
    sub_test_id = None
    
    if len(data_parts) == 2:
        owner_id = data_parts[1]
    elif len(data_parts) == 3:
        owner_id = data_parts[1]
        sub_test_id = data_parts[2]
        
    user_id = str(callback.from_user.id)
    user_lang = users_db.get(user_id, {}).get("lang", "uz")
    
    if owner_id == "default":
        q_list = list(default_questions_dict[user_lang])
    else:
        q_list = list(user_custom_tests[owner_id][sub_test_id]["questions"])
        
    random.shuffle(q_list)
    
    user_data[user_id] = {
        "score": 0,
        "current_q": 0,
        "playing_test_owner": owner_id,
        "playing_test_id": sub_test_id,
        "shuffled_options": [],
        "shuffled_questions": q_list
    }
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await send_question(callback.message.chat.id, user_id)
    await callback.answer()

async def send_question(chat_id: int, user_id: str):
    data = user_data.get(user_id)
    if not data:
        return
        
    current_q_index = data["current_q"]
    owner_id = data["playing_test_owner"]
    test_id = data["playing_test_id"]
    
    q_list = data["shuffled_questions"]
    
    if owner_id == "default":
        test_name = get_text(user_id, "default_test")
    else:
        test_name = user_custom_tests[owner_id][test_id]["name"]
    
    if current_q_index >= len(q_list):
        score = data["score"]
        total = len(q_list)
        percent = (score / total) * 100 if total > 0 else 0
        
        if percent == 100:
            status = get_text(user_id, "stat_100")
        elif percent >= 80:
            status = get_text(user_id, "stat_80")
        elif percent >= 50:
            status = get_text(user_id, "stat_50")
        else:
            status = get_text(user_id, "stat_0")
            
        if user_id in users_db:
            users_db[user_id]["total_score"] += score
            save_data(USERS_FILE, users_db)
            
        await bot.send_message(
            chat_id, 
            get_text(user_id, "finish", test_name, score, total, percent, status),
            reply_markup=get_menu_keyboard(user_id)
        )
        return
        
    q_data = q_list[current_q_index]
    options_copy = q_data["options"].copy()
    random.shuffle(options_copy)
    data["shuffled_options"] = options_copy 
    
    text = get_text(user_id, "q_header", test_name, current_q_index + 1, len(q_list), q_data['q'])
    
    builder = InlineKeyboardBuilder()
    for i, option in enumerate(options_copy):
        builder.add(InlineKeyboardButton(text=option, callback_data=f"ans_{current_q_index}_{i}"))
    
    builder.adjust(1)
    await bot.send_message(chat_id, text, reply_markup=builder.as_markup())


@dp.callback_query(F.data.startswith("ans_"))
async def handle_answer(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    
    if user_id not in user_data:
        await callback.answer(get_text(user_id, "err_session"), show_alert=True)
        return
        
    data_parts = callback.data.split('_', 2) 
    q_index = int(data_parts[1])
    opt_index = int(data_parts[2])
    
    if q_index != user_data[user_id]["current_q"]:
        await callback.answer(get_text(user_id, "err_answered"), show_alert=True)
        return
    
    owner_id = user_data[user_id]["playing_test_owner"]
    test_id = user_data[user_id]["playing_test_id"]
    
    q_list = user_data[user_id]["shuffled_questions"]
    question_dict = q_list[q_index]
    
    selected_option = user_data[user_id]["shuffled_options"][opt_index]
    correct_answer = question_dict["answer"]
    
    if selected_option == correct_answer:
        user_data[user_id]["score"] += 1
        await callback.answer(get_text(user_id, "correct"))
    else:
        await callback.answer(get_text(user_id, "wrong", correct_answer), show_alert=True)
        
    await callback.message.edit_reply_markup(reply_markup=None)
    user_data[user_id]["current_q"] += 1
    
    await send_question(callback.message.chat.id, user_id)

async def main():
    print("Ko'p tilli bot ishga tushmoqda...")  
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Bot to'xtatildi!")

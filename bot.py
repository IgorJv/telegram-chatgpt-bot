from email import message

from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, \
    CallbackQueryHandler, CommandHandler, ContextTypes
from credentials import CHATGPT_TOKEN
from gpt import ChatGptService, log_execution
from utils.util import load_message, load_prompt, send_text_buttons, send_text, \
    send_image, show_main_menu, Dialog, default_callback_handler

RANDOM = 'random'
MAIN = 'main'
GPT = 'gpt'
QUIZ = 'quiz'
START = 'start'
TALK = 'talk'
EMPTY = ""

@log_execution
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    dialog.mode = MAIN

    # load and display the main screen
    text = load_message(MAIN)
    await send_image(update, context, MAIN)
    await send_text(update, context, text)

    # display the main menu
    await show_main_menu(update, context, {
        START: 'Main menu',
        RANDOM: 'Get a random interesting fact 🧠',
        GPT: 'Ask ChatGPT a question 🤖',
        TALK: 'Talk to a famous personality 👤',
        QUIZ: 'Take a quiz ❓'
        # You can add a new command to the menu like this:
        # 'command': 'button text'
    })

    answer = await chat_gpt.add_message(update.message.text)
    await message.edit_text(answer)

dialog = Dialog()
dialog.mode = None

chat_gpt = ChatGptService(CHATGPT_TOKEN)
app = ApplicationBuilder().token(EMPTY).build()

app.add_handler(CommandHandler(START, start))


# You can register a command handler like this:
# app.add_handler(CommandHandler('command', handler_func))
@log_execution
async def gpt_dialog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text

    # notify the user that the response is being generated
    message = await send_text(update, context, 'Thinking about your question...')

    answer = await chat_gpt.add_message(user_text)
    await message.edit_text(answer)

@log_execution
async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    '''
        :param update:
        :param context:
        :return:
    '''

    if dialog.mode == GPT:
        await gpt_dialog(update, context)
    else:
        await start(update, context)


async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = load_prompt(RANDOM)

    await send_image(update, context, RANDOM)
    answer = await chat_gpt.send_question(prompt, '')
    await send_text_buttons(update, context, answer, {
        RANDOM: 'I want another random fact'
    })


quiz_data = {
    'task_1': 'sport',
    'task_2': 'cinema',
    'task_3': 'science',
    'task_4': 'history'
}

@log_execution
async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # prompt the user to choose a quiz topic
    await send_text_buttons(
        update,
        context,
        'Choose a topic to play:',
        quiz_data
    )

@log_execution
async def quiz_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    btn = update.callback_query.data
    await update.callback_query.answer()

    # prepare the prompt for ChatGPT
    to_chatgpt = quiz_data[btn]
    chat_gpt.set_prompt('Test your knowledge together with ChatGPT!')

    message = await send_text(update, context, 'Thinking about the answer...')
    answer = await chat_gpt.add_message(to_chatgpt)
    await message.edit_text(answer)

@log_execution
async def random_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    await random(update, context)

@log_execution
async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    dialog.mode = GPT
    prompt = load_prompt(GPT)
    message = load_message(GPT)
    chat_gpt.set_prompt(prompt)
    await send_image(update, context, GPT)
    await send_text(update, context, message)
    await show_main_menu(update, context, message)

app.add_handler(CommandHandler(GPT, gpt))
app.add_handler(CommandHandler(RANDOM, random))
app.add_handler(CommandHandler(QUIZ, quiz))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
# You can register a button handler like this:
# app.add_handler(CallbackQueryHandler(app_button, pattern='^app_.*'))
app.add_handler(CallbackQueryHandler(random_button, pattern='^random_.*'))
app.add_handler(CallbackQueryHandler(quiz_button, pattern='^quiz_.*'))
app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()

import os
from flask import Flask, request, render_template, flash, redirect, url_for, session
import cohere
import re
from werkzeug.security import generate_password_hash, check_password_hash

# Initialize the Flask app
app = Flask(__name__)
app.secret_key = 'your_secret_key'

# Replace 'your-api-key' with your Cohere API key
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
co = cohere.Client(COHERE_API_KEY)


# Placeholder for user data (email: hashed_password)
users = {}

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']

        flash('Your message has been sent!', 'success')
        return redirect(url_for('contact'))

    return render_template('contact.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        if email in users:
            flash('Email already registered! Please log in.', 'warning')
            return redirect(url_for('login'))

        # Store hashed password
        users[email] = generate_password_hash(password)
        flash('Signup successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        # Validate the login credentials
        if email in users and check_password_hash(users[email], password):
            session['user'] = email  # Store user in session
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials, please try again.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)  # Remove user from session
    flash('Logged out successfully.', 'info')
    return redirect(url_for('home'))

@app.route('/index')
def index():
    if 'user' not in session:
        flash('Please log in to access this page.', 'warning')
        return redirect(url_for('login'))

    return render_template('index.html', user=session['user'])

@app.route('/result')
def result():
    return render_template('result.html')

@app.route('/recommend', methods=['POST'])
def recommend():
    input_data = {
        'age': request.form['age'],
        'gender': request.form['gender'],
        'weight': request.form['weight'],
        'height': request.form['height'],
        'veg_or_nonveg': request.form['veg_or_nonveg'],
        'disease': request.form['disease'],
        'region': request.form['region'],
        'allergics': request.form['allergics'],
        'foodtype': request.form['foodtype']
    }

    prompt_template = (
        f"Diet Recommendation System:\n"
        f"Recommend the following based on these criteria:\n"
        f"Age: {input_data['age']}, Gender: {input_data['gender']}, Weight: {input_data['weight']}kg, Height: {input_data['height']}ft,\n"
        f"Veg/Non-Veg: {input_data['veg_or_nonveg']}, Disease: {input_data['disease']}, Region: {input_data['region']},\n"
        f"Allergies: {input_data['allergics']}, Preferred Food Type: {input_data['foodtype']}.\n\n"
        "### OUTPUT FORMAT ###\n"
        "Your response *MUST* strictly follow this format:\n\n"
        "Restaurant Names:\n"
        "- Name 1\n"
        "- Name 2\n\n"
        "Breakfast Options:\n"
        "- Option 1\n"
        "- Option 2\n\n"
        "Dinner Options:\n"
        "- Option 1\n"
        "- Option 2\n\n"
        "Snack Options:\n"
        "- Snack 1\n"
        "- Snack 2\n\n"
        "Workout Recommendations:\n"
        "- Workout 1\n"
        "- Workout 2\n\n"
        "Ensure the format and list structure are accurate."
    )

    try:
        response = co.generate(
            model='command-xlarge',
            prompt=prompt_template,
            max_tokens=500,
            temperature=0.3
        )

        raw_results = response.generations[0].text.strip()

        def reformat_output(raw_output):
            sections = ['Restaurant Names', 'Breakfast Options', 'Dinner Options', 'Snack Options', 'Workout Recommendations']
            formatted_output = {}
            for section in sections:
                pattern = rf"{section}:\n(.*?)(\n\n|$)"
                match = re.search(pattern, raw_output, re.DOTALL)
                if match:
                    items = match.group(1).strip().split('\n- ')
                    formatted_output[section] = [item.strip() for item in items if item]
                else:
                    formatted_output[section] = ["No recommendations available"]
            return formatted_output

        formatted_recommendations = reformat_output(raw_results)

        return render_template('result.html', recommendations=formatted_recommendations)

    except Exception as e:
        return f"An error occurred: {str(e)}"

if __name__ == '__main__':
    app.run(debug=True)

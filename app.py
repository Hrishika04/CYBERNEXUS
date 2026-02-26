from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory
from database import init_db, get_db
import sqlite3
from datetime import datetime
import secrets
import os

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'cyber-guardian-2025-secret'  # REQUIRED

# Initialize database
init_db()

# ==================== PWA ROUTES ====================

@app.route('/static/manifest.json')
def serve_manifest():
    return send_from_directory('static', 'manifest.json')

@app.route('/static/icon-<size>.png')
def serve_icon(size):
    return send_from_directory('static', f'icon-{size}.png')

@app.route('/service-worker.js')
def serve_service_worker():
    return send_from_directory('static', 'service-worker.js')

# ==================== DEBUG ROUTE ====================

@app.route('/debug')
def debug():
    import os
    template_dir = app.template_folder
    files = os.listdir(template_dir) if os.path.exists(template_dir) else []
    return f"""
    <h3>Template Folder: {template_dir}</h3>
    <p>Exists: {os.path.exists(template_dir)}</p>
    <p>Files: {files}</p>
    <hr>
    <a href="/">Home</a>
"""

# Helper function to get user data for templates
def get_user_data():
    return {
        'name': session.get('player_name', 'Agent'),
        'character': session.get('selected_character', 'cyber_sentinel'),
        'current_level': session.get('current_level', 1)
    }

# Quiz score calculation
def calculate_quiz_score(form_data, quiz_type, level_num):
    correct_answers = {
        'pre': {
            '1': {'1': 'b', '2': 'a', '3': 'b', '4': 'b', '5': 'b'},
            '2': {'1': 'b', '2': 'a', '3': 'b', '4': 'c', '5': 'b'},
            '3': {'1': 'b', '2': 'a', '3': 'b', '4': 'b', '5': 'b'},
            '4': {'1': 'b', '2': 'a', '3': 'b', '4': 'c', '5': 'b'},
            '5': {'1': 'b', '2': 'a', '3': 'b', '4': 'b', '5': 'b'}
        },
        'post': {
            '1': {'1': 'b', '2': 'b', '3': 'c', '4': 'b', '5': 'b'},
            '2': {'1': 'b', '2': 'b', '3': 'c', '4': 'b', '5': 'b'},
            '3': {'1': 'b', '2': 'b', '3': 'c', '4': 'a', '5': 'b'},
            '4': {'1': 'b', '2': 'b', '3': 'c', '4': 'b', '5': 'b'},
            '5': {'1': 'b', '2': 'b', '3': 'c', '4': 'b', '5': 'b'}
        }
    }
    score = 0
    for i in range(1, 6):
        q_key = f'{quiz_type}_q{i}'
        user_answer = form_data.get(q_key)
        correct_answer = correct_answers.get(quiz_type, {}).get(str(level_num), {}).get(str(i))
        if user_answer == correct_answer:
            score += 20  # 100 / 5 = 20
    return round(score)

# ==================== HOME & CHARACTER SELECTION ====================

@app.route('/')
def welcome():
    return render_template('welcome.html')

@app.route('/character_selection', methods=['GET', 'POST'])
def character_selection():
    if request.method == 'POST':
        player_name = request.form.get('player_name', '').strip()
        selected_character = request.form.get('selected_character')

        if not player_name or not selected_character:
            return "Error: Name and character required", 400

        # SAVE TO SESSION
        session['user_initialized'] = True
        session['player_name'] = player_name
        session['selected_character'] = selected_character
        session['current_level'] = 1
        # Generate or use player_id (use player_name as ID if not set)
        if not session.get('player_id'):
            session['player_id'] = player_name  # Use player_name as unique identifier

        return redirect(url_for('level_selection'))

    # GET → Show form
    return render_template('character_selection.html')
        

# ==================== LEVEL SELECTION ====================

@app.route('/level_selection')
def level_selection():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    # Fetch scores from database
    db = get_db()
    player_id = session.get('player_id') or session.get('player_name', 'unknown')
    
    cursor = db.execute('''
        SELECT level, score, medal 
        FROM player_progress 
        WHERE player_id = ? 
        ORDER BY level
    ''', (player_id,))
    
    level_data = []
    level_titles = {
        1: 'Phishing',
        2: 'Passwords',
        3: 'Social Engineering',
        4: 'Malware',
        5: 'Network Security'
    }
    
    # Create level data structure
    scores_dict = {}
    for row in cursor.fetchall():
        scores_dict[row['level']] = {
            'score': row['score'],
            'medal': row['medal']
        }
    
    # Build level_data array for all 5 levels
    for level in range(1, 6):
        score_data = scores_dict.get(level, {'score': 0, 'medal': None})
        level_data.append({
            'number': level,
            'title': level_titles.get(level, 'Unknown'),
            'score': score_data['score'],
            'medal': score_data['medal'] or ''
        })
    
    return render_template('level_selection.html', 
                         player_name=session['player_name'],
                         character=session['selected_character'],
                         level_data=level_data)

# ==================== LEADERBOARD ====================

@app.route('/leaderboard')
def leaderboard():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    db = get_db()
    player_scores = []
    player_id = session.get('player_id') or session.get('player_name', 'unknown')
    
    cursor = db.execute('''
        SELECT level, score, medal 
        FROM player_progress 
        WHERE player_id = ? 
        ORDER BY level
    ''', (player_id,))
    
    level_titles = {
        1: 'Phishing',
        2: 'Passwords',
        3: 'Social Engineering',
        4: 'Malware',
        5: 'Network Security'
    }
    
    for row in cursor.fetchall():
        player_scores.append({
            'level': row['level'],
            'title': f"Level {row['level']}: {level_titles.get(row['level'], 'Unknown')}",
            'score': row['score'],
            'medal': row['medal']
        })
    
    user_data = get_user_data()
    return render_template('leaderboard.html', user=user_data, scores=player_scores)

# ==================== LEVEL 1 ====================

@app.route('/level1_explain.html')
def level1_explain():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level1_explain.html', user=user_data)

@app.route('/level1_pre', methods=['GET', 'POST'])
def level1_pre_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        pre_score = calculate_quiz_score(request.form, 'pre', 1)
        session['level1_pre_score'] = pre_score
        session['level1_game_score'] = 0  # Initialize game score
        user_data = get_user_data()
        return render_template('level1_pre.html', pre_score=pre_score, user=user_data)
    
    user_data = get_user_data()
    return render_template('level1_pre.html', user=user_data)

@app.route('/level1')
def level1_game():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level1.html', user=user_data)


@app.route('/update_game_score', methods=['POST'])
def update_game_score():
    """Update game score and save to database if level is completed"""
    if not session.get('user_initialized'):
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.json
    level = data.get('level')
    score = data.get('score', 0)
    completed = data.get('completed', False)  # Whether the game is fully completed
    
    if not level:
        return jsonify({'error': 'Missing level'}), 400
    
    # Update session
    session[f'level{level}_game_score'] = score
    
    # If game is completed, calculate and save total score to database
    if completed:
        pre_score = session.get(f'level{level}_pre_score', 0)
        post_score = session.get(f'level{level}_post_score', 0)
        
        # Calculate total score based on level
        if level in [1, 2, 5]:
            total_score = pre_score + score + post_score
        elif level in [3, 4]:
            total_score = int((pre_score * 0.2) + (score * 0.5) + (post_score * 0.3))
        else:
            total_score = pre_score + score + post_score
        
        # Determine medal
        medal = None
        if level in [1, 2]:
            if total_score >= 240:
                medal = 'gold'
            elif total_score >= 180:
                medal = 'silver'
            elif total_score >= 150:
                medal = 'bronze'
        elif level in [3, 4]:
            if total_score >= 90:
                medal = 'gold'
            elif total_score >= 75:
                medal = 'silver'
            elif total_score >= 60:
                medal = 'bronze'
        elif level == 5:
            if total_score >= 240:
                medal = 'diamond'
            elif total_score >= 180:
                medal = 'gold'
            elif total_score >= 150:
                medal = 'silver'
            elif total_score >= 120:
                medal = 'bronze'
        
        # Save to database
        player_id = session.get('player_id') or session.get('player_name', 'unknown')
        player_name = session.get('player_name', 'Player')
        
        db = get_db()
        sublevel = 1
        if level == 2:
            sublevel = 10
        elif level == 5:
            sublevel = 4
        
        db.execute('''
            INSERT OR REPLACE INTO player_progress (player_id, player_name, level, sublevel, score, medal, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (player_id, player_name, level, sublevel, total_score, medal, datetime.now()))
        db.commit()
        
        # Update session
        session[f'level{level}_score'] = total_score
        session[f'level{level}_medal'] = medal
        
        return jsonify({
            'success': True, 
            'score': score,
            'total_score': total_score,
            'medal': medal
        })
    
    return jsonify({'success': True, 'score': score})

@app.route('/save_quiz_score', methods=['POST'])
def save_quiz_score():
    """API endpoint to save quiz scores to database without redirecting"""
    if not session.get('user_initialized'):
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.json
    level = data.get('level')
    quiz_type = data.get('quiz_type')  # 'pre' or 'post'
    form_data = data.get('answers', {})
    
    if not level or not quiz_type:
        return jsonify({'error': 'Missing level or quiz_type'}), 400
    
    # Calculate score
    if quiz_type == 'pre':
        score = calculate_quiz_score(form_data, 'pre', level)
        session[f'level{level}_pre_score'] = score
        session[f'level{level}_game_score'] = 0  # Initialize game score
    elif quiz_type == 'post':
        score = calculate_quiz_score(form_data, 'post', level)
        session[f'level{level}_post_score'] = score
        
        # Calculate total score for post-quiz
        pre_score = session.get(f'level{level}_pre_score', 0)
        game_score = session.get(f'level{level}_game_score', 0)
        
        # Different scoring for different levels
        if level in [1, 2, 5]:
            total_score = pre_score + game_score + score
        elif level in [3, 4]:
            total_score = int((pre_score * 0.2) + (game_score * 0.5) + (score * 0.3))
        else:
            total_score = pre_score + game_score + score
        
        # Determine medal based on level
        medal = None
        if level in [1, 2]:
            if total_score >= 240:
                medal = 'gold'
            elif total_score >= 180:
                medal = 'silver'
            elif total_score >= 150:
                medal = 'bronze'
        elif level in [3, 4]:
            if total_score >= 90:
                medal = 'gold'
            elif total_score >= 75:
                medal = 'silver'
            elif total_score >= 60:
                medal = 'bronze'
        elif level == 5:
            if total_score >= 240:
                medal = 'diamond'
            elif total_score >= 180:
                medal = 'gold'
            elif total_score >= 150:
                medal = 'silver'
            elif total_score >= 120:
                medal = 'bronze'
        
        # Save to database
        player_id = session.get('player_id') or session.get('player_name', 'unknown')
        player_name = session.get('player_name', 'Player')
        
        db = get_db()
        sublevel = 1
        if level == 2:
            sublevel = 10
        elif level == 5:
            sublevel = 4
        
        db.execute('''
            INSERT OR REPLACE INTO player_progress (player_id, player_name, level, sublevel, score, medal, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (player_id, player_name, level, sublevel, total_score, medal, datetime.now()))
        db.commit()
        
        # Update session
        session[f'level{level}_completed'] = True
        session[f'level{level}_medal'] = medal
        session[f'level{level}_score'] = total_score
        
        return jsonify({
            'success': True,
            'quiz_score': score,
            'pre_score': pre_score,
            'game_score': game_score,
            'total_score': total_score,
            'medal': medal
        })
    else:
        return jsonify({'error': 'Invalid quiz_type'}), 400
    
    return jsonify({
        'success': True,
        'quiz_score': score,
        'quiz_type': quiz_type
    })

@app.route('/level1_post', methods=['GET', 'POST'])
def level1_post_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        post_score = calculate_quiz_score(request.form, 'post', 1)
        pre_score = session.get('level1_pre_score', 0)
        game_score = session.get('level1_game_score', 0)
        total_score = pre_score + game_score + post_score
        
        # Determine medal
        medal = None
        if total_score >= 240:  # 80% of 300
            medal = 'gold'
        elif total_score >= 180:  # 60% of 300
            medal = 'silver'
        elif total_score >= 150:  # 50% of 300
            medal = 'bronze'
        
        # Save to database
        db = get_db()
        db.execute('''
            INSERT OR REPLACE INTO player_progress (player_id, player_name, level, sublevel, score, medal, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (session['player_id'], session.get('player_name'), 1, 1, total_score, medal, datetime.now()))
        db.commit()
        
        # Update session
        session['level1_completed'] = True
        session['level1_medal'] = medal
        session['level1_score'] = total_score
        
        user_data = get_user_data()
        return render_template('level1_post.html', 
                             post_score=post_score, 
                             pre_score=pre_score,
                             game_score=game_score,
                             total_score=total_score,
                             medal=medal,
                             user=user_data)
    
    user_data = get_user_data()
    return render_template('level1_post.html', user=user_data)

# ==================== LEVEL 2 ====================

@app.route('/level2_explain.html')
def level2_explain():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level2_explain.html', user=user_data)

@app.route('/level2_pre', methods=['GET', 'POST'])
def level2_pre_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        pre_score = calculate_quiz_score(request.form, 'pre', 2)
        session['level2_pre_score'] = pre_score
        session['level2_game_score'] = 0  # Initialize game score
        user_data = get_user_data()
        return render_template('level2_pre.html', pre_score=pre_score, user=user_data)
    
    user_data = get_user_data()
    return render_template('level2_pre.html', user=user_data)

@app.route('/level2_game')
def level2_game():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level2_game.html', user=user_data)


@app.route('/add_score/<int:points>')
def add_score(points):
    if not session.get('user_initialized'):
        return '', 401
    session['level2_game_score'] = session.get('level2_game_score', 0) + points
    return '', 204

@app.route('/level2_post', methods=['GET', 'POST'])
def level2_post_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        post_score = calculate_quiz_score(request.form, 'post', 2)
        pre_score = session.get('level2_pre_score', 0)
        game_score = session.get('level2_game_score', 0)
        total_score = pre_score + game_score + post_score
        
        # Determine medal
        medal = None
        if total_score >= 240:
            medal = 'gold'
        elif total_score >= 180:
            medal = 'silver'
        elif total_score >= 150:
            medal = 'bronze'
        
        # Save to database
        db = get_db()
        db.execute('''
            INSERT OR REPLACE INTO player_progress (player_id, player_name, level, sublevel, score, medal, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (session['player_id'], session.get('player_name'), 2, 10, total_score, medal, datetime.now()))
        db.commit()
        
        # Update session
        session['level2_completed'] = True
        session['level2_medal'] = medal
        session['level2_score'] = total_score
        
        user_data = get_user_data()
        return render_template('level2_post.html', 
                             post_score=post_score,
                             pre_score=pre_score,
                             game_score=game_score,
                             total_score=total_score,
                             medal=medal,
                             user=user_data)
    
    user_data = get_user_data()
    return render_template('level2_post.html', user=user_data)

# ==================== LEVEL 3 ====================

@app.route('/level3_explain.html')
def level3_explain():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level3_explain.html', user=user_data)

@app.route('/level3_pre', methods=['GET', 'POST'])
def level3_pre_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        correct = {'pre_q1': 'b', 'pre_q2': 'a', 'pre_q3': 'b', 'pre_q4': 'b', 'pre_q5': 'b'}
        score = sum(1 for k, v in correct.items() if request.form.get(k) == v)
        pre_score = int((score / 5) * 100)
        session['level3_pre_score'] = pre_score
        session['level3_game_score'] = 0  # Initialize game score
        user_data = get_user_data()
        return render_template('level3_pre.html', pre_score=pre_score, user=user_data)
    
    user_data = get_user_data()
    return render_template('level3_pre.html', user=user_data)

@app.route('/level3')
def level3_game():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level3.html', user=user_data)


@app.route('/level3_post', methods=['GET', 'POST'])
def level3_post_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        correct = {'post_q1': 'b', 'post_q2': 'b', 'post_q3': 'c', 'post_q4': 'a', 'post_q5': 'b'}
        score = sum(1 for k, v in correct.items() if request.form.get(k) == v)
        post_score = int((score / 5) * 100)
        
        pre_score = session.get('level3_pre_score', 0)
        game_score = session.get('level3_game_score', 0)
        final_score = int((pre_score * 0.2) + (game_score * 0.5) + (post_score * 0.3))
        
        medal = 'gold' if final_score >= 90 else 'silver' if final_score >= 75 else 'bronze' if final_score >= 60 else None
        
        # Save to database
        db = get_db()
        db.execute('''
            INSERT OR REPLACE INTO player_progress (player_id, player_name, level, sublevel, score, medal, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (session['player_id'], session.get('player_name'), 3, 1, final_score, medal, datetime.now()))
        db.commit()
        
        # Update session
        session['level3_completed'] = True
        session['level3_medal'] = medal
        session['level3_score'] = final_score
        session['level3_post_score'] = post_score
        session['level3_final_score'] = final_score
        
        user_data = get_user_data()
        return render_template('level3_post.html', 
                             post_score=post_score, 
                             pre_score=pre_score, 
                             game_score=game_score, 
                             final_score=final_score, 
                             medal=medal,
                             user=user_data)
    
    user_data = get_user_data()
    return render_template('level3_post.html', user=user_data)

# ==================== LEVEL 4 ====================

@app.route('/level4_explain.html')
def level4_explain():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_explain.html', user=user_data)

@app.route('/level4_pre', methods=['GET', 'POST'])
def level4_pre_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        correct = {'pre_q1': 'b', 'pre_q2': 'a', 'pre_q3': 'b', 'pre_q4': 'c', 'pre_q5': 'b'}
        score = sum(1 for k, v in correct.items() if request.form.get(k) == v)
        pre_score = int((score / 5) * 100)
        session['level4_pre_score'] = pre_score
        session['level4_game_score'] = 0  # Initialize game score
        user_data = get_user_data()
        return render_template('level4_pre.html', pre_score=pre_score, user=user_data)
    
    user_data = get_user_data()
    return render_template('level4_pre.html', user=user_data)

@app.route('/level4_intro')
def level4_intro():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_intro.html', user=user_data)

@app.route('/level4_stage1')
def level4_stage1():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_stage1.html', user=user_data)

@app.route('/level4_stage2')
def level4_stage2():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_stage2.html', user=user_data)

@app.route('/level4_stage3')
def level4_stage3():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_stage3.html', user=user_data)

@app.route('/level4_stage4')
def level4_stage4():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_stage4.html', user=user_data)

@app.route('/level4_stage5')
def level4_stage5():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_stage5.html', user=user_data)

@app.route('/level4_stage6')
def level4_stage6():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level4_stage6.html', user=user_data)

@app.route('/level4_post', methods=['GET', 'POST'])
def level4_post_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        correct = {'post_q1': 'b', 'post_q2': 'b', 'post_q3': 'c', 'post_q4': 'b', 'post_q5': 'b'}
        score = sum(1 for k, v in correct.items() if request.form.get(k) == v)
        post_score = int((score / 5) * 100)
        
        pre_score = session.get('level4_pre_score', 0)
        game_score = session.get('level4_game_score', 0)
        final_score = int((pre_score * 0.2) + (game_score * 0.5) + (post_score * 0.3))
        
        medal = 'gold' if final_score >= 90 else 'silver' if final_score >= 75 else 'bronze' if final_score >= 60 else None
        
        # Save to database
        db = get_db()
        db.execute('''
            INSERT OR REPLACE INTO player_progress (player_id, player_name, level, sublevel, score, medal, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (session['player_id'], session.get('player_name'), 4, 1, final_score, medal, datetime.now()))
        db.commit()
        
        # Update session
        session['level4_completed'] = True
        session['level4_medal'] = medal
        session['level4_score'] = final_score
        session['level4_post_score'] = post_score
        session['level4_final_score'] = final_score
        
        user_data = get_user_data()
        return render_template('level4_post.html', 
                             post_score=post_score, 
                             pre_score=pre_score, 
                             game_score=game_score, 
                             final_score=final_score, 
                             medal=medal,
                             user=user_data)
    
    user_data = get_user_data()
    return render_template('level4_post.html', user=user_data)

# ==================== LEVEL 5 ====================

@app.route('/level5_explain.html')
def level5_explain():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level5_explain.html', user=user_data)

@app.route('/level5_pre', methods=['GET', 'POST'])
def level5_pre_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        pre_score = calculate_quiz_score(request.form, 'pre', 5)
        session['level5_pre_score'] = pre_score
        session['level5_game_score'] = 0  # Initialize game score
        user_data = get_user_data()
        return render_template('level5_pre.html', pre_score=pre_score, user=user_data)
    
    user_data = get_user_data()
    return render_template('level5_pre.html', user=user_data)

@app.route('/level5_intro')
def level5_intro():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level5_intro.html', user=user_data)

@app.route('/level5_stage1')
def level5_stage1():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level5_stage1.html', user=user_data)

@app.route('/level5_stage2')
def level5_stage2():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level5_stage2.html', user=user_data)

@app.route('/level5_stage3')
def level5_stage3():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level5_stage3.html', user=user_data)

@app.route('/level5_stage4')
def level5_stage4():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level5_stage4.html', user=user_data)


@app.route('/level5_victory')
def level5_victory():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    user_data = get_user_data()
    return render_template('level5_victory.html', user=user_data)

@app.route('/level5_post', methods=['GET', 'POST'])
def level5_post_quiz():
    if not session.get('user_initialized'):
        return redirect(url_for('welcome'))
    
    if request.method == 'POST':
        post_score = calculate_quiz_score(request.form, 'post', 5)
        pre_score = session.get('level5_pre_score', 0)
        game_score = session.get('level5_game_score', 0)
        total_score = pre_score + game_score + post_score
        
        # Determine medal
        medal = None
        if total_score >= 240:
            medal = 'diamond'
        elif total_score >= 180:
            medal = 'gold'
        elif total_score >= 150:
            medal = 'silver'
        elif total_score >= 120:
            medal = 'bronze'
        
        # Save to database
        db = get_db()
        db.execute('''
            INSERT OR REPLACE INTO player_progress (player_id, player_name, level, sublevel, score, medal, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (session['player_id'], session.get('player_name'), 5, 4, total_score, medal, datetime.now()))
        db.commit()
        
        # Update session
        session['level5_completed'] = True
        session['level5_medal'] = medal
        session['level5_score'] = total_score
        
        user_data = get_user_data()
        return render_template('level5_post.html', 
                             post_score=post_score,
                             pre_score=pre_score,
                             game_score=game_score,
                             total_score=total_score,
                             medal=medal,
                             user=user_data)
    
    user_data = get_user_data()
    return render_template('level5_post.html', user=user_data)

# ==================== RUN ====================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
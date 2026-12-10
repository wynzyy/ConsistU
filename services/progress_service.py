from services import achievement_service, challenge_service, habit_service


def complete_with_rewards(user_id, habit_id):
    pesan = []
    baru = habit_service.complete_habit(user_id, habit_id)
    if baru:
        kejadian = challenge_service.sync_challenges(user_id)
        pesan += challenge_service.event_lines(kejadian)
        for lencana in achievement_service.check_and_award(user_id):
            pesan.append(f"🏅 {lencana['name']}  (+{lencana['bonus_points']} poin)")
    return pesan


def undo_completion(user_id, habit_id):
    habit_service.uncomplete_habit(user_id, habit_id)
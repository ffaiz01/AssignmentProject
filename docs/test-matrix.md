# Test matrix

Run every test from the project root with `python -m pytest`.

Files are under `tests/`. "api/auth" means `tests/api/test_auth_api.py`, "unit/rules" means
`tests/unit/test_rules.py`, and so on.

## Required scenario

| ID | Behaviour | File | Test |
| --- | --- | --- | --- |
| TC01 | Four users register | api/auth | `test_tc01_four_users_register` |
| TC02 | Four users log in and receive tokens | api/auth | `test_tc02_four_users_log_in_and_receive_tokens` |
| TC03 | Olga's request without a token is rejected | api/auth | `test_tc03_olga_without_a_token_cannot_create_a_post` |
| TC04 | Olga creates a Tech post | api/posts | `test_tc04_olga_creates_a_tech_post` |
| TC05, TC06, TC07 | Nick and Mary post; Tech shows three new posts | api/posts | `test_tc05_tc06_tc07_tech_browsing_returns_three_new_posts` |
| TC08, TC09, TC10 | Likes and dislikes give the expected counts | api/interactions | `test_tc08_tc09_tc10_reaction_counts` |
| TC11 | Mary cannot react to her own post | api/interactions | `test_tc11_mary_cannot_react_to_her_own_post` |
| TC12, TC13 | Two comments each; browsing shows counts and comments | api/interactions | `test_tc12_tc13_comments_and_counts_when_browsing` |
| TC14, TC15 | Nestor creates a Health post; Health browsing returns it | api/posts | `test_tc14_tc15_health_browsing_returns_only_the_health_post` |
| TC16 | Mary comments on the live Health post | api/interactions | `test_tc16_mary_comments_on_nestors_live_health_post` |
| TC17 | Mary cannot react after expiry | api/interactions | `test_tc17_mary_cannot_react_after_expiry` |
| TC18 | Expired Health post keeps its comment | api/posts | `test_tc18_expired_health_post_keeps_its_history` |
| TC19 | Expired Sport browsing is empty | api/posts | `test_tc19_expired_sport_browsing_is_empty` |
| TC20 | Mary's post is the most-active Tech post | api/ranking | `test_tc20_marys_post_is_the_most_active_tech_post` |

## Additional cases

| Requirement | File | Test |
| --- | --- | --- |
| Duplicate registration | api/auth | `test_duplicate_registration_is_rejected` |
| Incorrect login | api/auth | `test_incorrect_login_is_rejected_the_same_way` |
| Missing, invalid, expired and wrongly signed tokens on all six business endpoints | api/auth | `test_business_endpoints_reject_bad_tokens`, `test_business_endpoints_accept_a_valid_token` |
| Token lifetime | api/auth, unit/security | `test_login_token_expires_after_thirty_minutes`, `test_token_expires_by_the_supplied_clock` |
| Token signature and claims | unit/security | `test_token_round_trip_and_claims`, `test_token_with_wrong_signature_is_rejected`, `test_malformed_token_is_rejected`, `test_token_with_bad_claims_is_rejected`, `test_unsigned_token_is_rejected` |
| Passwords hashed and never returned | api/auth, unit/security | `test_passwords_are_hashed_and_never_returned`, `test_password_is_hashed_and_verified`, `test_same_password_gets_a_different_hash_each_time` |
| Registration input and email case | api/auth | `test_invalid_registration_is_rejected`, `test_eight_character_password_is_accepted`, `test_email_is_lowercased_and_login_ignores_case` |
| Invalid posts, including blank text and expiry without a timezone | api/posts | `test_invalid_post_is_rejected_and_not_stored`, `test_missing_post_field_is_rejected`, `test_unix_number_expiry_has_no_explicit_timezone_and_is_rejected` |
| Expiry offset converted to UTC | api/posts, unit/rules | `test_expiry_with_an_offset_is_converted_to_utc`, `test_expiry_compares_instants_across_timezones` |
| Invalid topic, status or identifier | api/posts | `test_invalid_filter_topic_or_id_is_rejected`, `test_post_id_too_large_for_sqlite_is_a_client_error` |
| Missing resources | api/posts | `test_missing_post_returns_404` |
| Topic and status filters | api/posts | `test_browsing_filters_by_topic_and_status`, `test_browsing_with_no_posts_is_empty` |
| Multiple-topic posts | api/posts, api/ranking | `test_multi_topic_post_appears_once_under_each_topic`, `test_repeated_topic_is_stored_once`, `test_multi_topic_post_is_ranked_in_each_topic` |
| User taken from the token, not the request | api/posts, api/interactions | `test_author_comes_from_the_token_not_the_request`, `test_comment_and_reaction_user_come_from_the_token` |
| Repeated and switched reactions | api/interactions, unit/rules | `test_repeated_reaction_counts_once`, `test_switched_reaction_replaces_the_previous_one`, `test_count_reactions`, `test_count_reactions_accepts_a_generator` |
| Invalid reactions and empty comments | api/interactions | `test_invalid_reaction_is_rejected`, `test_empty_comment_is_rejected` |
| Authors may comment on their own live posts | api/interactions | `test_author_can_comment_on_own_live_post` |
| Self-reaction rule | unit/rules | `test_author_cannot_react_to_own_live_post`, `test_other_user_can_react_to_live_post` |
| 404, then 409, then 403 | api/interactions, unit/rules | `test_checks_run_in_order_404_then_409_then_403`, `test_expiry_is_checked_before_self_reaction` |
| Before, at and after expiry | api/posts, api/interactions, unit/rules | `test_status_at_the_expiry_boundary`, `test_expiry_one_microsecond_after_creation_is_accepted`, `test_interactions_at_the_expiry_boundary`, `test_expiry_boundary`, `test_interaction_allowed_until_expiry` |
| Expired posts reject comments and reactions | api/interactions | `test_expired_post_rejects_comments_and_repeated_or_switched_reactions` |
| Activity is likes plus dislikes only | api/ranking, unit/rules | `test_either_reaction_beats_a_newer_post`, `test_comments_do_not_affect_the_ranking`, `test_most_active_adds_likes_and_dislikes` |
| Ranking ties: newest, then lowest identifier | api/ranking, unit/rules | `test_ranking_tie_goes_to_the_newest_post`, `test_ranking_full_tie_goes_to_the_lowest_id`, `test_most_active_tie_goes_to_newest`, `test_most_active_full_tie_goes_to_lowest_id` |
| Empty ranking | api/ranking, unit/rules | `test_empty_ranking_without_posts_in_the_topic`, `test_empty_ranking_when_every_post_has_expired`, `test_most_active_of_nothing_is_none` |
| A live post with no reactions can win | api/ranking, unit/rules | `test_live_post_without_reactions_beats_a_busier_expired_post`, `test_most_active_can_have_zero_reactions` |
| Data survives a restart | api/health_and_persistence | `test_data_survives_closing_and_reopening_the_application` |
| Public health check and documentation | api/health_and_persistence | `test_health_is_public`, `test_api_documentation_is_public` |

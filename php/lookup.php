<?php
// Usage: php lookup.php <username>. Prints one JSON line; no login is used.
require __DIR__ . '/vendor/autoload.php';

error_reporting(E_ERROR);

$username = $argv[1] ?? '';
if (!preg_match('/^[A-Za-z0-9._]{1,30}$/', $username)) {
    echo json_encode(['ok' => false, 'error' => 'invalid username']);
    exit;
}

$instagram = new \InstagramScraper\Instagram();
\InstagramScraper\Instagram::curlOpts([CURLOPT_TIMEOUT => 15]);

$errors = [];
foreach (['getAccount', 'getAccountInfo'] as $method) {
    try {
        $account = $instagram->$method($username);
        echo json_encode(['ok' => true, 'user' => [
            'id' => (string) $account->getId(),
            'full_name' => $account->getFullName(),
            'biography' => $account->getBiography(),
            'profile_pic_url_hd' => $account->getProfilePicUrlHd() ?: $account->getProfilePicUrl(),
            'edge_followed_by' => ['count' => $account->getFollowedByCount()],
            'edge_follow' => ['count' => $account->getFollowsCount()],
            'edge_owner_to_timeline_media' => ['count' => $account->getMediaCount()],
            'is_private' => $account->isPrivate(),
        ]]);
        exit;
    } catch (\Throwable $e) {
        // The message can carry the whole response body.
        $errors[] = $method . ': ' . substr(get_class($e) . ' ' . $e->getMessage(), 0, 120);
    }
}
echo json_encode(['ok' => false, 'error' => implode('; ', $errors)]);
